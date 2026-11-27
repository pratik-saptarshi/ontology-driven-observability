# Ontology-Driven Observability: OSS Enablement Shortlist and Single-Operator Pilot

**Source post:** Netflix TechBlog, "Ontology-Driven Observability: Building an End-to-End Knowledge Graph at Netflix Scale", by Prasanna Vijayanathan and Renzo Sanchez-Silva, 16 Oct 2026 — https://netflixtechblog.com/ontology-driven-observability-building-an-end-to-end-knowledge-graph-at-netflix-scale-421392cf5adf

**Research date:** 4 Nov 2026. **Method:** primary sources only where stated (official docs, project READMEs, W3C specs, repo licence files). Where a claim rests on a secondary aggregator or a search snippet rather than the project's own page, it is flagged as such. Anything not verified is marked **NOT VERIFIED** — it is not presented as fact.

**Scope warning:** this is a *small-scale pilot* plan for one operator and a handful of services. It is deliberately **not** a Netflix-scale deployment plan. Netflix's numbers in the post (65M concurrent streams for one event, 2B+ requests/day, 38M real-time logging events/second, ~49,000-entry software catalog, 12 ontology namespaces, 13 correlation signal types) are context, not targets.

---

## 1. The Netflix model, in brief

### The problem

An investigation that should be mechanical takes ~4 hours, and almost none of it is hard computation. Most of it is reconstructing relationships the observability systems already knew but had never written down in a form a human or machine could query. Each system is internally coherent and externally isolated: Atlas knows applications and time series, Radar knows thresholds and firing history, incident.io knows severities and responders, PagerDuty knows rotations, Spinnaker knows what shipped and when, and Slack history holds the reasoning no query engine can reach. Worse, the systems disagree on identity: a thing that is an *application* in one system is a *service* in a second and a *cluster* in a third, with names differing by suffix, casing, or a rename only a few people remember. The post's diagnosis: this is a **data-modelling problem**, not a dashboard problem — and, in 2026, not an "add agents" problem either, because agents without the right context hallucinate, which is unacceptable on-call.

### The answer: an Observability Ontology

An ontology is a formal specification of types, the properties they carry, and the relationships they may have. Its unit is the **triple** (subject–predicate–object). The post's example:

```turtle
api-gateway  rdf:type       ops:Application .
api-gateway  ops:ownedBy    "Team Bedrock" .
api-gateway  ops:deployedIn "us-east-1" .
INC-5377     rdf:type       ops:Incident .
INC-5377     ops:affects    api-gateway .
INC-5377     ops:severity   "SEV 2" .
```

That lets one query — *"Which incidents affected applications owned by Team Bedrock in us-east-1?"* — replace lookups across incidents, Spinnaker, and Radar. The ontology is built on the W3C stack: **RDF** for the data model, **OWL** for the ontology, **SHACL** for validation, **SPARQL** for querying — chosen because the standards are "well specified and widely implemented, which keeps the model portable across graph stores."

The graph itself is persisted in **QuipuDB**, described in the post as "our homegrown RDF graph database, a distributed quad store based on redb, a Rust-based embedded key value db". Every harvest also produces a **full Turtle serialization for archival**, which the authors say proved more useful for debugging than expected.

The ontology is organised into **twelve namespaces**, each owning one operational domain (the post shows this only as a figure, so the namespace list is **NOT VERIFIED** from the text and is not reproduced here).

### Two modelling decisions that matter

1. **No generic `Service` type.** "Service" means four different things across Netflix tooling, so applications resolve to exactly one type, `ops:Application`, and **every one is validated against a software catalog of roughly 49,000 entries before the entity is created**. Unvalidated strings — usernames, team names, dependency names scraped from network topology — never become applications. Dependency edges are also **capped in both directions**, because one popular service can carry thousands of reverse dependencies and would otherwise dominate the graph.
2. **Model human reasoning, not just telemetry.** Incident chat carries hypotheses tried and discarded, the mitigation that worked, and who knew why. A 200-message, 50-person, 15-service incident channel becomes ordered triples, so that knowledge does not evaporate when the channel goes quiet.

### Determinism from non-determinism: the Enricher contract

LLMs summarise discussions, fuzzy matching resolves names, and a probabilistic engine proposes causal chains — none deterministic. The trick is a pipeline ("ladder") that drives entropy down: the ontology constrains the output space so tightly that a stochastic process yields a deterministic contract. The post's example: a model may produce any prose, but its output must fit `category IN ["incident", "question", "discussion", "decision"]` and `sentiment IN ["positive", "neutral", "negative", "urgent"]`, producing a deterministic triple.

**Dozens of enrichers** run over the graph, each with a deliberately narrow contract:

```
fetch noisy input → analyze (may be stochastic) → emit TYPED triples
```

Three invariants hold across all enrichers:

- every entity carries an `rdf:type`;
- every URI follows a single naming scheme;
- the catalog gates every `ops:Application`.

Two operational choices: the pipeline runs **sequentially** (load graph, add triples, save) to remove a category of race conditions, at a wall-clock cost Netflix accepts; and calls to external systems (metrics, logs, events) are **best-effort**, so a slow downstream API degrades the graph but never blocks the harvest.

### The correlation engine

The engine reads **thirteen signal types** — log errors, metric anomalies, slow and failed traces, alerts, incidents, deployments, config changes, experiments, autoscaling, commits, end-to-end bottlenecks, and error patterns (the post names twelve explicitly; the thirteenth is not enumerated in the text). It searches for paths among them. Some ordered pairs are known to be causal and carry a high prior weight (deployment before log error, config change before metric anomaly, failed trace before incident). Others with high correlation become correlation chains. Chains are **scored on temporal proximity and severity inside a ten-minute window, and anything under 0.6 confidence is discarded**. The engine's role is to **propose with evidence, not to conclude**: chains are stored along with the graph records used to create them, and the confidence travels with the claim (the worked example is a 0.87 chain) so a human or agent can weigh it.

### The knowledge flywheel and AutoRCA

Each harvest cycle turns four steps — **Observe** (collect signals), **Enrich** (add typed triples), **Infer** (find patterns invisible in raw data), **Adapt** (feed knowledge back so established patterns become detection rules). Over cycles, patterns become encoded knowledge and then "wisdom" (e.g. "api-gateway deploys cause 40% of SEV-2s").

On top sits **AutoRCA**, described as "our internal agentic AI solution, built with a set of specialist agents coordinated around one question". The division of labour works only because the ontology is the interface: each specialist learns one vocabulary — the graph's — and reads/writes triples about the same `ops:Application` without needing to know the other specialists exist.

### Principles for a second attempt (verbatim intent, paraphrased tightly)

- Model identity before anything else: one authoritative catalog per entity kind, validated before entity creation.
- Treat the ontology as code: versioned, reviewed, tested, changed by pull request.
- Separate concepts from instances: concepts change on a human timescale, instances continuously.
- Build on open standards (RDF, OWL, SHACL, SPARQL) so no consumer is tied to one implementation.
- Constrain stochastic tools with a type system — "the principle we would defend hardest".
- Make enrichment best-effort and ordered.
- Model human reasoning alongside machine telemetry.
- **Keep humans as the approvers**: agents propose fixes, enrichers, and ontology changes; every proposal goes through a human-in-the-loop review process.

### What comes next at Netflix (not OSS, not a pilot target)

Automatic RCA with ranked graph-backed hypotheses, then automated remediation (targeted rollback, traffic shift, code change), then self-healing infrastructure — plus a proof of concept integrating the Observability Ontology with **Upper**, described as "the domain-modeling language at the heart of Netflix's Unified Data Architecture (UDA)". Upper is a Netflix-internal concern for this report; see §8.

---

## 2. The standards layer (what RDF / OWL / SHACL / SPARQL are)

| Standard | What it is | Why Netflix uses it | Primary source |
|---|---|---|---|
| RDF | Data model: everything is a subject–predicate–object triple (or quad, with a named graph). Turtle is the human-readable serialisation Netflix archives. | Portable, implementation-neutral facts. | W3C RDF 1.2 Concepts; see SHACL 1.2 docs referencing it below. |
| OWL | Web Ontology Language: classes, properties, axioms (subclass, domain/range, equivalence) — the schema/vocabulary layer. | Lets the ontology say what an `ops:Application` *is*, not just label strings. | W3C OWL 2 (referenced by pySHACL's OWL-RL expansion and Protégé's OWL 2 support). |
| SHACL | Shapes Constraint Language: describes the *structure* of RDF graphs and validates data graphs against shapes graphs. The 2017 version is a W3C Recommendation; SHACL 1.2 is in Working Draft. | The gate that turns "LLM emitted something plausible" into "this graph conforms". | https://www.w3.org/TR/shacl/ (2017 Recommendation, cited by pySHACL); SHACL 1.2 Core Working Draft https://www.w3.org/TR/shacl12-core/ |
| SPARQL | Query (and update) language for RDF, plus the SPARQL Protocol / Graph Store Protocol over HTTP. | The single query that replaces the 3-tool lookup. | https://www.w3.org/TR/sparql11-query/ (referenced from Jena/Fuseki docs). |

Practical note for the pilot: **you do not need OWL reasoning on day one**. RDFS-level vocabulary plus SHACL validation covers the Netflix contract (typed entities, single URI scheme, catalog gate). Full OWL 2 DL reasoning (Protégé + HermiT/Pellet) is a later, optional step — and a common beginner trap is to model deep class hierarchies before any instance data exists. Netflix's own advice points the other way: identity first, concepts separated from instances, ontology as code.

---

## 3. OSS shortlist table

"RDF/SPARQL" = native RDF model + SPARQL query support (not "can be converted to RDF with effort"). "Maturity" is the activity signal actually shown by the source consulted, dated as shown — re-check before adopting, since several of these moved during 2026.

| Project | Netflix layer it replaces | Licence | RDF / SPARQL | Maturity / activity signal (as shown by source) | Main limitation |
|---|---|---|---|---|---|
| Apache Jena + Fuseki (+ TDB2) | Graph store + SPARQL endpoint + SHACL validation (QuipuDB analog) | Apache-2.0 | **Yes / Yes** | Jena 6.2.0, 27 Jul 2026 (Maven Central record) | JVM footprint; TDB2 is single-machine, transactional-only, no autocommit mode |
| RDFLib (Python) | Harvester/enricher toolkit: build, parse, serialise, query graphs in-process | BSD-3-Clause | **Yes / Yes** (SPARQL 1.1 queries + updates) | 7.6.0 current, Feb 2026 (rdflib.dev); 7.1.3 was Jan 2025 | In-process library, not a server store; not for concurrent multi-writer serving |
| pySHACL | SHACL gate for every harvest | **NOT VERIFIED from primary licence file in this pass** (RDFLib family; check repo LICENSE before adoption) | RDF in / validation report out; no SPARQL endpoint | PyPI record shown as 0.30.0; README CLI shown as 0.27.0 in older crawl — version drift in sources, pin and verify | Python-speed validation; SHACL-SPARQL / advanced features need `advanced=True` and care |
| Oxigraph (Rust) | Embeddable RDF store; closest OSS shape to QuipuDB's "Rust quad store" idea | MIT **or** Apache-2.0 (dual, at your option) | **Yes / Yes** (SPARQL 1.1 Query/Update/Federated) | README current (crawled Oct/Nov 2026); project itself warns it is "in heavy development and SPARQL query evaluation has not been optimized yet"; crates at 0.x | 0.x semver (breaking changes possible); query optimiser immature; no built-in SHACL |
| Protégé (Desktop) | Ontology authoring (OWL) — optional for the pilot | BSD-2-Clause | RDF/OWL editing; **no SPARQL store** (it is an editor, not a database) | 5.6.8 reported Sep 2025 (secondary source; primary release page not re-checked here) | Desktop Java/Swing app; heavy for a one-person pilot; prefer Turtle-in-git first |
| TerminusDB | Versioned knowledge-graph store (git-like branches/diffs for graphs) | Apache-2.0 | RDF semantics via JSON-LD document API; **SPARQL: No** — native query languages are WOQL (datalog) and GraphQL, per its own README | 12.0.8, 12 Oct 2026 (secondary); README advertises a 12.1 release candidate with vector search | Different query language from Netflix's SPARQL contract; learning WOQL is a second vocabulary to maintain |
| Virtuoso Open Source Edition | Large-scale RDF store + SPARQL + SQL in one engine | GPL-2.0 | **Yes / Yes** (SPARQL with extensions) | 7.2.17, 7 May 2026 (secondary) | GPL-2.0 copyleft; large multi-model engine — operational overkill for a pilot |
| Blazegraph | (Would-be) RDF/SPARQL store — **DO NOT ADOPT for new work** | GPL-2.0 | **Yes / Yes** | **Archived by owner 23 Mar 2026; code last updated 16 Apr 2023** | Dead upstream; listed here only because it is still cited in older guides |
| Neo4j Community Edition | LPG alternative (comparison only, not the pilot's store) | GPLv3 (Community) | **No** — property graph, Cypher | Official docs: CE is "fully functional… suitable for single-instance deployments", open source under GPLv3 | No native RDF/SPARQL; GPLv3; clustering/backups are Enterprise (commercial) |
| JanusGraph | LPG alternative, distributed property graph (comparison only) | Apache-2.0 | **No** — property graph, Gremlin (TinkerPop) | No recent release verified in this pass — **NOT VERIFIED**; docs describe Cassandra/HBase/Bigtable backends | Needs a storage backend cluster (Cassandra/HBase…); wildly oversized for a pilot |
| Kuzu | LPG alternative, embedded (comparison only) | MIT | **No** — property graph, Cypher | **Archived 10 Oct 2025; final release 0.11.3** (upstream, after acquisition) | Dead upstream; community forks exist but were **NOT VERIFIED** here — do not start new work on upstream Kuzu |
| Backstage (+ software catalog) | Identity/catalog gate (Netflix's ~49k-entry catalog analog) | Apache-2.0 | No (YAML entities, JSON API) | CNCF Incubation project (ex-Spotify); docs current; CLI has `catalog validate` | Full developer-portal platform — far heavier than a pilot catalog; see §5 for the right-sized alternative |
| OpenTelemetry (+ Collector) | MELT ingestion: instrumentation + collection | Apache-2.0 | No (telemetry, not RDF) | Current docs; `service.name` is a **Required** resource attribute, `service.instance.id` must make the (namespace, name, instance) triplet globally unique | OTel gives you telemetry, not identity: `service.name` is whatever the deployer set — the catalog gate still has to validate it |
| Prometheus / Grafana / Loki / Tempo / Jaeger | MELT storage + visualisation (metrics / dashboards / logs / traces) | Grafana stack: **AGPL-3.0-only** (Grafana, Loki, Tempo, each with Apache-2.0 exceptions listed in their LICENSING.md); Jaeger: **Apache-2.0**; Prometheus licence: **NOT VERIFIED in this pass** | No | Tempo GA since Jun 2021; Jaeger v1 reached end-of-life 31 Dec 2025 per secondary source — use Jaeger v2 / OTel-native backends for new work | Four-plus moving parts; for the pilot, start with Prometheus + Grafana only and add Loki/Tempo when a real incident needs them |
| Pydantic (+ Pydantic AI) | LLM structured output + validation (Enricher determinism trick, layer 1) | MIT | No | Pydantic AI docs current; `output_type` constrains the model to a Pydantic schema and feeds validation errors back for retry | Validates *shape*, not *truth*: a schema-valid hallucinated service name still fails only at the catalog gate — which is why the gate must be separate |
| Outlines | Constrained decoding (stronger Enricher determinism, local models) | Apache-2.0 | No | 1.x API (`model(prompt, output_type)`); 1.3 reported Oct 2026 (secondary source) | Only helps when you run the model locally (Transformers/vLLM/llama.cpp); hosted APIs need their own structured-output mode + Pydantic re-validation anyway |
| LangGraph | Agent orchestration (AutoRCA analog, orchestration layer) | MIT | No | 1.0 GA Oct 2025 (secondary); official site: "single, multi-agent, hierarchical" control flows, human-in-the-loop, checkpointing | Orchestration only — it does not give you the ontology, the catalog, or the evidence discipline; those are your code |
| CrewAI | Agent orchestration (AutoRCA analog, role-based alternative) | MIT | No | 1.15.22 reported 16 Sep 2026 (secondary) | Role/backstory framing is looser than LangGraph's explicit state graph; easier to start, easier to let agents improvise past the vocabulary |
| redb (Rust) | The key-value layer under Netflix's QuipuDB — **building block only, not a graph store** | MIT **or** Apache-2.0 | No | README (via mirror): "undergoing active development, and should be considered beta quality… not widely deployed in production"; last commit 31 Oct 2026 per aggregator (secondary) | You would still have to build quad indexing, SPARQL, and transactions yourself — that *is* QuipuDB, and it is not a pilot task |
| Netflix Atlas | Netflix's own telemetry platform — **listed for completeness, NOT recommended for the pilot** | Apache-2.0 | No | Repo `Netflix/atlas`; Maven artefacts at 1.8.0-rc.40/41, Oct 2025; last push shown 29 Oct 2024 in one aggregator (sources disagree — verify) | In-memory dimensional time-series DB built for Netflix's hosted service shape; adopting it means adopting a Scala service, not just a library |
| Netflix Spinnaker | Netflix's own CD platform — **listed for completeness, NOT recommended for the pilot** | Apache-2.0 (per Netflix OSS centre; licence file not re-checked here) | No | Netflix OSS centre names Spinnaker as its open-source CD platform; repo `spinnaker/spinnaker` active | A multi-service platform, not a deployment-event feed; for the pilot, git tags / release events are the Deployment signal |

---

## 4. Detailed per-project notes

### 4.1 Ontology layer

**Apache Jena / Fuseki — the default server choice.**
Jena is the Apache Semantic Web framework: RDF API, ARQ (SPARQL 1.1 query engine), rule-based inference, TDB native storage, and Fuseki as the HTTP SPARQL server. Fuseki's own quickstart publishes an RDF file at `http://localhost:3030/<name>/sparql` and a TDB database with `fuseki-server --loc=<DATABASE> <name>`. Sources: https://jena.apache.org/documentation/tdb2/ and https://jena.staged.apache.org/documentation/fuseki2/fuseki-quick-start.html (staged docs mirror; prefer jena.apache.org at adoption time). Jena also ships its own SHACL implementation (`jena-shacl`: SHACL Core + SHACL SPARQL Constraints, `shacl validate --shapes SHAPES.ttl --data DATA.ttl`, plus a `fuseki:shacl` service operation) — https://jena.apache.org/documentation/shacl/ . If you pick Jena, you get store + endpoint + validator from one project, at the cost of running a JVM service.

**RDFLib — the default harvester/enricher toolkit.**
A pure-Python package for working with RDF: parsers/serialisers for RDF/XML, N3, N-Triples, N-Quads, Turtle, TriG, TriX, JSON-LD, plus a SPARQL 1.1 implementation supporting both queries and updates, and remote SPARQL endpoints. That is exactly the pilot's harvester shape: build a `Graph` in Python, serialise to Turtle for archival (mirroring Netflix's Turtle-per-harvest habit), and run SPARQL in-process before anything touches a server. Source: https://github.com/rdflib/rdflib/blob/HEAD/docs/index.md and https://rdflib.dev/ (which also notes 7.6.0 as current, Feb 2026, and a version 8 expected later in 2026). Licence BSD-3-Clause per package metadata shown in search results.

**pySHACL — the Python SHACL gate.**
Pure-Python validator of RDF data graphs against SHACL shapes graphs, built on RDFLib, with OWL-RL-based expansion as an option. It states adherence to the SHACL Recommendation of 20 Jul 2017 (https://www.w3.org/TR/shacl/). CLI form: `pyshacl -s /path/to/shapesGraph.ttl -m -i rdfs -a -j -f human /path/to/dataGraph.ttl`. Source: https://github.com/rdflib/pyshacl/blob/HEAD/README.md . Caveats: the PyPI record shown was 0.30.0 while an older README crawl showed 0.27.0 — pin the version you install and read its own FEATURES.md; SHACL-SPARQL and advanced features are not all on by default (`advanced=True` / `-a` matters). Licence: **NOT VERIFIED** from the repo licence file during this pass — check before adopting.

**Oxigraph — the Rust option, and the honest QuipuDB-adjacent choice.**
"Oxigraph is both a graph database and a RDF and SPARQL toolkit… a compliant, safe, and fast graph database based on the RocksDB key-value store", implementing SPARQL Query, Update, and Federated Query, with Turtle/TriG/N-Triples/N-Quads/RDF/XML/JSON-LD I/O, plus standalone crates (`oxrdf`, `oxrdfio`, `spargebra`, `sparopt`, `sparesults`) for reuse in other Rust projects. Dual MIT/Apache-2.0. Source: https://github.com/oxigraph/oxigraph/blob/main/README.md . Its own warning matters for planning: "in heavy development and SPARQL query evaluation has not been optimized yet", and its crates are 0.x — pin versions and expect breaking changes. It is the right *shape* for a Rust pilot (embedded, SPARQL-native, RocksDB-backed — compare QuipuDB's redb-backed quad store), but it is not a mature drop-in for Jena, and it has no SHACL: pair it with pySHACL/Jena validation, or validate in RDFLib before loading.

**Protégé — authoring, optional.**
Stanford's free, open-source ontology editor for OWL 2, BSD-2-Clause, desktop (Java). WebProtégé is the collaborative web variant, also BSD-2-Clause: https://protegewiki.stanford.edu/wiki/WebProtege . For the pilot, Protégé is *optional*: a 5-class ontology in Turtle, reviewed by pull request, is more in the spirit of Netflix's "ontology as code" than a desktop GUI workflow. Bring Protégé in only if the ontology grows past what diff review in git can comfortably hold.

**redb — what QuipuDB is built on, and what it is not.**
A simple, portable, high-performance, ACID, embedded key-value store in pure Rust, loosely inspired by LMDB, storing copy-on-write B-trees; dual MIT/Apache-2.0. Its README warns it "should be considered beta quality" and "has not been widely deployed in production systems (at least to my knowledge)". Source via mirror: https://raw.githubusercontent.com/Kerollmops/redb/master/README.md (mirror of the upstream repo; verify against `cberner/redb` at adoption time). Conclusion: redb explains QuipuDB's *storage* choice; it does not give you a graph database. Do not build a quad store on redb for a pilot.

### 4.2 Graph stores: RDF-native vs property-graph, honestly compared

The decision that matters is not "which graph database is best" but **which contract you want to keep**:

- **RDF-native (Jena/TDB2, Oxigraph, Virtuoso, TerminusDB-adjacent):** data is triples/quads with global IRIs; the query language is SPARQL; schemas are OWL/SHACL; serialisation (Turtle) is standardised and diffable. This is Netflix's contract, and it is the only one that keeps the "portable across graph stores" property the post cites. Cost: SPARQL is a smaller hiring pool than SQL/Cypher, and RDF tooling UX lags property-graph tooling.
- **Labelled property graph / LPG (Neo4j/Cypher, JanusGraph/Gremlin, Kuzu/Cypher):** nodes/edges carry native properties; traversals and visual exploration are typically nicer; Cypher/Gremlin are arguably easier to learn. Cost: no standard RDF serialisation, no SHACL, no SPARQL — you re-implement the ontology contract yourself, and you lose the "one vocabulary, many stores" portability. If you choose LPG, you are choosing a *different* system from Netflix's, and you should say so explicitly.

Embeddability: Oxigraph (Rust library + CLI + Python bindings per its docs) and RDFLib (in-process) embed; Jena/Fuseki is a server; TerminusDB is a server with git-like versioning; Neo4j CE is a single-instance server; JanusGraph is a distributed system requiring a storage backend. For one VM, embeddable or single-server wins.

**TDB2 specifics (Jena's native store):** "TDB2 is a component of Apache Jena for RDF storage and query… can be used as a high performance RDF store on a single machine… can be used with Apache Jena Fuseki", transactional only, no autocommit mode, and **not compatible with TDB1**. Source: https://jena.apache.org/documentation/tdb2/ . That single-machine scope is a feature for the pilot, not a flaw — Netflix's distribution problem is not yours.

**TerminusDB specifics:** its own README (fetched 4 Nov 2026) describes it as "the open-source knowledge graph database with git-like version control for graphs and vectors. Branch, merge, diff and hybrid search any commit", linking JSON/JSON-LD documents through a document API, with "REST API, GraphQL, WOQL and using RDF semantics", and full Turtle/RDF/XML document support listed under Enterprise features. Source: https://github.com/terminusdb/terminusdb/blob/HEAD/README.md . Licence Apache-2.0 per that README's licence section. The versioning story is genuinely attractive for "ontology as code" (branch a schema change, diff a harvest) — but WOQL/GraphQL is not SPARQL, so it breaks the pilot's single-query-language rule unless you accept a translation layer. Recommendation: admire, do not adopt for Phase 1–3; revisit if versioned-graph diffing becomes the bottleneck.

**Virtuoso specifics:** OpenLink Virtuoso Open-Source Edition is a multi-model RDBMS integrating relational, graph, and document models, "a Linked Data deployment platform with support for RDF, SPARQL and semantic web applications", GPLv2. Source: https://github.com/openlink/virtuoso-opensource/blob/HEAD/README.md . Powerful and proven at scale; GPLv2 + multi-model complexity make it a poor pilot default.

**Blazegraph / Kuzu warnings (repeat, because both still appear in guides):** Blazegraph's organisation was marked archived 23 Mar 2026 and its database repo last updated 16 Apr 2023 (GPL-2.0). Kuzu's repo was archived 10 Oct 2025 with 0.11.3 as final release. Neither should anchor new work in late 2026.

### 4.3 Identity / catalog gate

**Backstage — the real OSS equivalent, and why the pilot should not run it yet.**
Backstage is an open framework for building developer portals, "powered by a centralized software catalog", now a CNCF Incubation project (created at Spotify). Licence Apache-2.0 per its README. Source: https://github.com/spotify/backstage (redirects to the current `backstage/backstage` home; verify the canonical org at adoption time).

How identity resolution / validation actually works in Backstage (from its own docs, not from analogy):

- Entities are declared in `catalog-info.yaml` (kind, `metadata.name`, `spec.owner`, relations like `dependsOn`/`consumesApis`).
- The catalog backend ingests via **entity providers**, applies **policies** (baseline shape rules) and **processors** (validate, analyse, mutate raw entity data), then **stitches** the outputs into the final entity served by the API. Ingestion applies only coarse validation (kind, name, namespace); the more precise rules run in processing. Orphaned/unprocessable entities get a `backstage.io/orphan: 'true'` annotation.
- The CLI offers `catalog validate` ("Validate an entity YAML file or standard input against the catalog schema") and `catalog list`/`get`/`register`/`unregister`.
- Sources: https://backstage.io/docs/features/software-catalog/life-of-an-entity/ and https://backstage.io/docs/next/tooling/cli/commands/

That maps well onto Netflix's gate (authoritative list → validate before creating the entity → reject unvalidated strings), but Backstage is a *platform*: frontend + backend + database + plugin assembly. For a handful of services, the pilot's catalog is a **versioned YAML/JSON file in git plus a lookup function in the harvester** (Phase 0, §9). The rule is the same — unknown name ⇒ no `ops:Application` triple, and the rejection is logged — without operating a portal. Graduate to Backstage when the service count, team count, or ownership-lookup UI demand it, and keep the pilot's URI scheme (`https://ops.example.invalid/app/<catalog-name>`) stable so the migration is a data load, not a remodel.

**Alternatives, briefly:** a plain git-tracked catalog (pilot choice); Backstage (the standard OSS answer at team scale); internal CMDB/service-registry APIs (only if one already exists — do not build a CMDB as a side quest). **NOT VERIFIED** in this pass: any claim about a specific "Backstage alternative" product's current licence or activity — evaluate separately if Backstage is rejected for a concrete reason.

**Identity detail from OpenTelemetry that the pilot reuses:** OTel semantic conventions make `service.name` a Required resource attribute ("MUST be the same for all instances of horizontally scaled services", falling back to `unknown_service:<executable>`), and `service.instance.id` must make the (namespace, name, instance) triplet globally unique. Source: https://opentelemetry.io/docs/specs/semconv/resource/service/ . The pilot's harvester should treat `service.name` as a *claim to be checked against the catalog*, never as identity itself — OTel guarantees the attribute exists, not that it matches your catalog.

### 4.4 MELT ingestion

**OpenTelemetry** is the instrumentation and collection layer: SDKs emit metrics/events/logs/traces with resource attributes (`service.name`, `service.namespace`, `service.version`, `k8s.*`, `deployment.*`, …); the **Collector** (core + contrib, Apache-2.0) receives, processes (including OTTL transforms), and exports to backends. The Collector is where a pilot harvester can most cheaply add an entity-ID discipline: enrich/rename `service.name` at collection time so downstream stores agree, and export the same signal to both the MELT backend *and* the graph harvester.

**The Grafana "LGTM" stack, honestly sized:** Prometheus (metrics), Grafana (visualisation/alerting), Loki (logs, "like Prometheus, but for logs", AGPL-3.0-only), Tempo (traces, "open source… deeply integrated with Grafana, Prometheus, and Loki… can ingest… Jaeger, Zipkin, and OpenTelemetry", AGPL-3.0-only), plus Mimir for Prometheus-compatible long-term metrics. Sources: https://grafana.com/oss/tempo/?pg=grafana-loki-tempo-relicensing-to-agplv3&plcmt=in-text and the Loki README via https://github.com/grafana/loki/tree/05176e445b90597379c268e799b0fb86b8629b9e . **Jaeger** (Apache-2.0, CNCF) is the alternative trace backend; Jaeger v2 runs on the OTel Collector and accepts OTLP directly, and v1's end-of-life was 31 Dec 2025 per a secondary source — do not start on v1. **Prometheus licence: NOT VERIFIED in this pass** (the search conflated Jaeger/Prometheus results); check `prometheus/prometheus` LICENSE before adopting — do not assume.

**What already emits the entity IDs a graph needs:** OTel resource attributes (`service.name`, `service.namespace`, `service.version`, `service.instance.id`); Prometheus labels (whatever the scrape config / OTel mapping sets — labels are only as disciplined as the mapping); trace span attributes (`service.name`, `deployment.environment`, peer-service attributes); Loki log labels (same caveat); deployment events (git SHA/tag, environment) from the CI/CD system. The gap Netflix's catalog gate closes is precisely that none of these *validates* the name — that is the harvester's job (§9, Phase 2).

**For the pilot, do not deploy the whole LGTM stack on day one.** Prometheus + Grafana (or even OTel Collector → log/file exporter + a hand-written harvester reading the Collector's output) is enough to produce the first Deployment and Incident triples. Add Loki/Tempo when a Phase 3 correlation rule needs a log-error or slow-trace signal that metrics alone cannot supply.

### 4.5 Harvesters / enrichers: the determinism trick in OSS form

Netflix's Enricher contract has three enforceable layers, and OSS gives you one tool per layer:

1. **Shape constraint (cheap, always on):** Pydantic models. Pydantic AI's docs show the pattern directly: set `output_type` on an Agent and "constrain the LLM to return data that matches your Pydantic model schema"; when validation fails, "Pydantic AI feeds the validation errors back to the model and asks it to retry". Source: https://pydantic.dev/docs/validation/dev/examples/pydantic_ai/ . Pydantic AI is MIT-licensed (https://pydantic.dev/pydantic-ai). The same pattern works without any agent framework: `model_validate()` on the LLM's JSON, reject on `ValidationError`, retry bounded (e.g. 2 attempts), then fail the harvest for that input — best-effort degradation, per Netflix.
2. **Token-level constraint (stronger, local models only):** Outlines compiles a Pydantic model / JSON Schema / regex / grammar into a constraint on token sampling, so the first generation is already valid. Licence Apache-2.0 per secondary skill sources; upstream repo `dottxt-ai/outlines` — verify the current 1.x API (`model(prompt, output_type)`) and licence file at adoption time, since the 0.x API was removed in 1.x. Key honesty note from those same sources: constrained output guarantees *shape, not truth* — a valid JSON object can still hold a wrong service name. That is why layer 3 exists.
3. **Graph constraint (the actual Netflix gate, framework-independent):** after Pydantic/Outlines, map the validated JSON to triples **only** through a function that (a) assigns `rdf:type` from a closed enum, (b) builds URIs from one template, (c) looks every `ops:Application` name up in the catalog and drops/rejects unknowns, (d) runs pySHACL (or Jena SHACL) and refuses to archive non-conformant graphs. Steps (a)–(d) are ~100 lines of Python with RDFLib + pySHACL. No framework sells you this; it is the pilot's most important code, and it should be the most boring code in the repo.

The sequential, best-effort pipeline shape (load → enrich in order → save; a slow downstream degrades, never blocks) is a *design choice*, not a library: implement the harvester as a single-threaded script with per-source timeouts and a per-source "degraded" flag recorded as a triple, rather than reaching for a workflow engine.

### 4.6 Correlation engine: the biggest gap

**Plain statement: there is no good OSS equivalent of Netflix's correlation engine.** Nothing verified in this pass offers, as one maintained project: 13 typed signals + ordered-pair causal priors + temporal-proximity/severity scoring in a 10-minute window + a 0.6 confidence threshold + chains stored with their evidence, over an RDF graph.

What exists instead — building blocks and adjacent projects, each with a clear mismatch:

- **A hand-written rule engine over SPARQL results (pilot choice).** One SPARQL query per ordered pair (e.g. Deployment → LogError within 10 minutes for the same application), a small scoring function (recency weight + severity weight), a threshold (start at Netflix's 0.6, tune from your own incidents), and a `CorrelationChain` node whose edges point at the evidence triples. This is ~200 lines, fully inspectable, and it *is* the Netflix design at pilot scale. Its limitation is also Netflix's: priors are hand-set, and the engine proposes, never concludes.
- **Grafana alerting / Prometheus recording rules:** good for "metric crossed threshold", not for multi-signal causal chains with evidence.
- **ClickStack (ClickHouse + HyperDX + OTel Collector):** unifies logs/traces/metrics/sessions in one store and supports cross-correlation queries; it is a *unified observability UI*, not a causal-chain engine with confidence thresholds, and it is not RDF. Source: https://github.com/clickhouse/clickstack/blob/HEAD/README.md . Useful if the pilot outgrows Prometheus/Grafana, not a correlation replacement.
- **Small/early RCA projects (evaluate, do not anchor on):** PulseLens (mobile observability, OTel-based, LLM-as-explainer with ranked hypotheses — https://hackernoon.com/pulselens-an-open-source-ai-investigation-engine-for-mobile-observability , secondary write-up, repo `Uthejmopathi/PulseLens` not verified here), IRCAE (Rust, SCM/Bayesian causal inference, self-described Apache-2.0 open-source project — https://dev.to/muhammad_lutfimuzaki_/stop-chasing-symptoms-how-we-built-an-autonomous-root-cause-analysis-engine-in-rust-2g8d , secondary write-up), MicroGuard (Kubernetes RCA, multi-phase scoring — https://microguard.dineshsai.com/ , vendor site). None was verified against its own repo/docs in this pass, and none is RDF/SPARQL-native. Treat any of them as a research spike, not a starter-stack member.
- **Commercial/closed analogs (for orientation only, not OSS):** Dynatrace Davis (deterministic RCA over a topology/causal graph), Datadog Bits AI SRE, BigPanda event correlation — cited in third-party plans, not evaluated here, and not open source.

The honest pilot conclusion: **build the correlation rule yourself, keep it tiny, and keep the evidence attached**. The 0.6 threshold and 10-minute window are starting parameters to calibrate against your own incidents, not constants of nature — Netflix tuned them on Netflix's incident distribution.

### 4.7 Agent layer (AutoRCA analog)

**LangGraph (recommended orchestration layer).** LangChain's low-level orchestration framework for stateful, controllable agents: explicit graphs of nodes/edges, shared typed state, checkpointing, streaming, and **human-in-the-loop interrupts**. It supports "single, multi-agent, hierarchical" control flows. MIT-licensed. Source: https://www.langchain.com/langgraph . How to constrain it to one ontology vocabulary (this is your code, not a framework feature):

- Give every specialist agent exactly **one tool**: a SPARQL query function over the pilot graph (read-only), plus a structured-output schema (Pydantic) for its findings. No free-form tool use, no web search, no direct MELT-backend access in Phase 4.
- Require every finding to cite graph URIs (the evidence), and render the agent's answer as: hypothesis + confidence + evidence URIs + the SPARQL that produced them. If the agent cannot cite a URI, the finding is dropped.
- Put the human approver gate in the graph itself: LangGraph's interrupt/checkpoint lets the run pause before any write, remediation proposal, or ontology change, and resume only on human approval. Netflix's rule — "let agents propose… route every proposal through a review process with humans in the loop" — becomes a node in the graph, not a policy document.

**CrewAI (role-based alternative).** Python framework for role-based agent crews (agents with role/goal/backstory + tasks, sequential or hierarchical processes) and event-driven Flows. MIT-licensed; repo `crewAIInc/crewAI`. It is easier to start than LangGraph and its role metaphor maps nicely onto Netflix's "specialist agents" language — but its looser structure makes it easier for an agent to improvise past the vocabulary, so the same single-tool + citation discipline matters more, not less. Its commercial control plane (CrewAI AMP) is separate from the MIT framework.

**Pydantic AI (typed single-agent alternative).** If Phase 4 turns out to need one careful agent rather than a crew, Pydantic AI's typed `Agent` with `output_type`, dependency injection, and validation-retry is the smallest correct tool — and it composes with the §4.5 Pydantic layer rather than adding a second validation story.

**What no framework gives you:** the ontology itself, the catalog gate, the evidence discipline, or the human-approval workflow. Any vendor or framework claim to "AutoRCA in a box" should be treated as unproven until it demonstrates SPARQL-cited evidence and a human gate.

### 4.8 Netflix's own OSS: verified vs internal-only

| Netflix system (as named in the post) | Status | Evidence |
|---|---|---|
| Spinnaker (deployment) | **Open source** | Netflix's own OSS centre: "these AMIs are deployed to AWS using our Continuous Delivery Platform, Spinnaker" under open-source tooling. Source: https://netflix.github.io/ . Repo `spinnaker/spinnaker`. Pilot relevance: none — use git/release events instead. |
| Atlas (telemetry platform) | **Open source** (code), hosted-service shape at Netflix | Repo `Netflix/atlas`, "In-memory dimensional time series database", Apache-2.0; contributing guide references the APLv2 licence and https://github.com/Netflix/atlas. Source: https://raw.githubusercontent.com/Netflix/atlas/main/CONTRIBUTING.md . Pilot relevance: none — Prometheus/OTel covers the pilot's metrics. |
| Spectator (Atlas client library) | **Open source** (named on the same OSS-centre page) | Same Netflix OSS-centre page as Spinnaker. Not separately verified here; not needed for the pilot. |
| QuipuDB (RDF graph DB) | **Internal-only as far as this post shows** — described as "our homegrown RDF graph database"; no public repo is named or linked in the post | Treat as internal. OSS analog: Jena/Fuseki or Oxigraph (§4.2). Do not claim a public QuipuDB repo exists. |
| AutoRCA (agentic RCA) | **Internal-only as far as this post shows** — described as "our internal agentic AI solution"; no public repo named or linked | Treat as internal. OSS analog: LangGraph/CrewAI/Pydantic AI + your evidence discipline (§4.7). |
| Radar (alerting) | **Internal system as named in the post** ("our alerting system"); no OSS claim made in the post | Treat as internal. Do not confuse with unrelated projects sharing the name "Radar" — none was verified here. OSS analog for the pilot: Grafana alerting / Prometheus Alertmanager. |
| Upper (domain-modelling language, UDA) | **Netflix-internal** as described — "the domain-modeling language at the heart of Netflix's Unified Data Architecture"; the post announces a proof of concept, not a release | Treat as internal. No pilot action. |
| incident.io / PagerDuty / Slack (named as surrounding systems) | Third-party commercial products, not Netflix OSS | Named in the post only as systems the graph must integrate with. Pilot analogs: whatever incident tracker / chat you already use, ingested as text, not re-platformed. |

Rule for future claims: a Netflix system is "open source" only when a public repo or the Netflix OSS centre says so. The post's adjectives — "our homegrown", "our internal", "our alerting system" — are the signal for internal-only.

---

## 5. Gaps / no-equivalent notes (the honest list)

1. **No OSS correlation engine** matching Netflix's design (§4.6). Build one rule at a time; do not buy or adopt a lookalike and pretend it is the same thing.
2. **No OSS QuipuDB / AutoRCA / Radar / Upper.** The two most load-bearing Netflix components (store, agent system) are internal. The OSS replacements are Jena/Oxigraph and LangGraph — similar shapes, not ports.
3. **No maintained Blazegraph or upstream Kuzu.** Both are archived; older guides that recommend them are stale as of 2026.
4. **No turnkey "ontology as code" CI for operations ontologies.** The pieces exist (git + SHACL CLI + PR review), but nobody ships "ontology CI for ops graphs" as a product. The pilot's CI job (validate Turtle + SHACL on PR, fail on non-conformance) is a 20-line workflow you write once.
5. **Identity is the unsolved-by-tooling part.** OTel, Prometheus labels, and trace attributes all *carry* names; none *validates* them. Every OSS stack in this report still needs the catalog-gate function from §4.5. If a vendor claims otherwise, ask to see the rejection path for an unknown service name.
6. **Human-reasoning ingestion is manual at pilot scale.** Netflix enriches incident Slack channels with LLMs; a one-person pilot should hand-write the 2–3 triples that matter from a real incident retro (hypothesis tried, mitigation that worked, who knew why) rather than building a Slack→LLM→triple pipeline before the graph has proven useful.
7. **Scale claims do not transfer.** Netflix's caps (dependency edges capped both ways), sequential pipeline, and best-effort degradation are responses to *their* scale. At pilot scale the same choices are still good defaults (they keep the graph debuggable), but do not cite Netflix's numbers as justification for pilot sizing.

---

## 6. Pilot plan: one operator, a handful of services, one VM

**Assumptions.** 3–8 services, 1–3 teams, git hosting you already use, one VM (2 vCPU / 4 GB RAM is plenty; the graph will be thousands of triples, not millions). No new platform to operate beyond one RDF store process (or none — RDFLib in-process is a valid Phase 1–2 store). Time budget: roughly one focused weekend to Phase 3, plus one evening for Phase 4. **Stop rule:** if a phase does not replace a real lookup you actually performed during a real incident, do not advance to the next phase.

**Repository layout (all in git — this *is* the "ontology as code" step):**

```
ops-graph/
  ontology/ops.ttl          # classes + properties (Turtle)
  ontology/shapes.ttl       # SHACL shapes
  catalog/services.yaml     # the authoritative catalog (Phase 0)
  harvesters/deployments.py # Phase 2
  harvesters/incidents.py   # Phase 2 (manual JSON in, triples out)
  graph/                    # Turtle archives, one file per harvest (git-ignored or committed? see Phase 2)
  queries/incidents-by-team.rq
  correlation/rule_deploy_logerror.py
  agents/query_agent.py     # Phase 4 only
```

### Phase 0 — Identity catalog (half a day; do not skip)

1. Write `catalog/services.yaml`: one entry per service — `name` (lowercase, hyphenated, the *only* spelling), `owner_team`, `repo`, `environments`. This file is the catalog. Every other phase looks names up here.
2. Freeze the URI scheme and write it down in `ontology/ops.ttl` as a comment + a builder function:
   - Application: `https://ops.example.invalid/app/<catalog-name>` (use a domain you control in real life; `.invalid` here marks the example).
   - Deployment: `…/deploy/<service>/<git-sha-short>`; Incident: `…/incident/<tracker-id>`.
3. Acceptance: a second person (or future-you in a week) can add a service by editing one file and opening a PR, and can state the URI for any service without asking anyone.
4. **Do not** install Backstage in this phase. Revisit only when: >20 services, >3 teams editing the catalog, or someone asks for a UI to browse ownership.

### Phase 1 — Minimal ontology (half a day)

Five classes, capped edges, nothing else. Resist the urge to model the world:

```turtle
@prefix ops: <https://ops.example.invalid/ontology#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

ops:Application  a rdfs:Class .
ops:Deployment   a rdfs:Class .
ops:Incident     a rdfs:Class .
ops:Team         a rdfs:Class .
ops:Dependency   a rdfs:Class .   # reified edge, so it can carry a cap + a reason

ops:ownedBy      a rdf:Property .  # Application -> Team
ops:deployedIn   a rdf:Property .  # Application/Deployment -> string (environment)
ops:deploys      a rdf:Property .  # Deployment -> Application
ops:deployedAt   a rdf:Property .  # Deployment -> xsd:dateTime
ops:commit       a rdf:Property .  # Deployment -> string (git SHA)
ops:affects      a rdf:Property .  # Incident -> Application
ops:severity     a rdf:Property .  # Incident -> string ("SEV 1" | "SEV 2" | "SEV 3")
ops:dependsOn    a rdf:Property .  # Application -> Application
```

Rules, written as SHACL in the same PR (see Phase 2 for the validator):

- Every `ops:Application` must have exactly one `ops:ownedBy` and at least one `ops:deployedIn`.
- Every `ops:Incident` must have at least one `ops:affects` and exactly one `ops:severity` from the closed list.
- **Dependency cap (Netflix's rule, pilot-sized):** at most 20 outgoing and at most 50 incoming `ops:dependsOn` edges per application — enforced in the harvester (drop + log beyond the cap), with a SHACL `sh:maxCount` as a backstop. Tune the numbers when a real service hits them; the point is that the cap exists *before* a popular service floods the graph.
- Concepts vs instances: `ontology/ops.ttl` (classes/properties) changes by PR with review; instance data (deployments, incidents) is generated, never hand-edited in the ontology file.

Acceptance: `ontology/ops.ttl` + `ontology/shapes.ttl` merge via PR, and a reviewer who has never seen the project can read the Turtle and state what each class means.

### Phase 2 — One harvester + SHACL validation + Turtle archival (one day)

Build **one** harvester first — deployments, because the data is clean and the source already exists:

1. **Input:** git tags / release events (or CI deploy notifications) for your services: service name as claimed, git SHA, environment, timestamp.
2. **Catalog gate:** look the claimed name up in `catalog/services.yaml`. Unknown ⇒ **no triple**, and a log line `REJECTED unknown application: <name> (source: <event>)`. This rejection log is a feature: it is how you discover renames and typos.
3. **Typed emission (RDFLib):** every emitted node gets `rdf:type`; URIs come only from the Phase 0 builder; the Deployment node gets `ops:deploys`, `ops:commit`, `ops:deployedAt`, `ops:deployedIn`.
4. **SHACL gate:** run pySHACL (`pyshacl -s ontology/shapes.ttl -d graph/harvest-<date>.ttl`) or Jena's `shacl validate`. Non-conformant ⇒ harvest fails, nothing is loaded, the report is kept next to the Turtle. Do not "fix up" data after validation; fix the harvester or the shapes, by PR.
5. **Turtle archival (Netflix's habit, pilot-sized):** each harvest writes `graph/harvest-YYYYMMDD-HHMM.ttl` — full serialisation, committed or stored as an artefact, so any past state is diffable with `git diff` / `diff`. Load the latest harvest into your store (RDFLib in-process, or Fuseki/Oxigraph if you want an HTTP endpoint — decide once, at the end of this phase, based on whether anyone besides you queries it).
6. **Second harvester (only after the first is boring):** incidents, from a hand-written JSON file per incident (tracker ID, severity, affected services, timestamps, plus 2–3 "reasoning" triples: hypothesis tried, mitigation that worked). Manual JSON in Phase 2 is correct — it forces you to decide what reasoning is worth keeping before automating its extraction.

Acceptance: run the deployment harvester twice; the second run is idempotent (same triples, no duplicates — use the deployment URI as the dedup key); deliberately feed it an unknown service name and watch it reject, not invent; a non-conformant Turtle fails the gate with a readable report.

### Phase 3 — One correlation rule + one SPARQL query that replaces a 3-tool lookup (one day)

**The query first (the payoff):** the Netflix example, pilot-sized — *"Which incidents affected applications owned by Team Bedrock in us-east-1?"* becomes your query, with your team and environment names:

```sparql
PREFIX ops: <https://ops.example.invalid/ontology#>
SELECT ?incident ?app ?severity WHERE {
  ?incident a ops:Incident ;
            ops:affects ?app ;
            ops:severity ?severity .
  ?app a ops:Application ;
       ops:ownedBy ?team ;
       ops:deployedIn "us-east-1" .
  ?team a ops:Team .
  FILTER(?team = <https://ops.example.invalid/team/bedrock>)
}
```

(Adjust the team representation to your Phase 1 model — literal vs Team node — and keep the query in `queries/` under version control. The acceptance test is not that the query runs; it is that it replaces three lookups you actually did last incident: incident tracker + deploy log + ownership doc.)

**The correlation rule (exactly one):** Deployment → LogError (or, if you have no log pipeline yet, Deployment → Incident) for the same application within 10 minutes:

1. SPARQL (or a Python scan of the harvest) finds ordered pairs (Deployment D, signal S) for the same `ops:Application` where `0 ≤ time(S) − time(D) ≤ 10 min`.
2. Score: `confidence = 0.5 × recency_weight + 0.5 × severity_weight`, where recency decays linearly across the window and severity maps SEV1→1.0, SEV2→0.7, SEV3→0.4. (Your weights will differ; write them down and tune from real incidents.)
3. Threshold: discard below **0.6** (Netflix's starting point, adopted explicitly as a starting point, not a law).
4. Store the surviving chain **with its evidence**: a `ops:CorrelationChain` node (add it to the ontology by PR) with `ops:confidence`, `ops:basedOn` edges to the Deployment and signal nodes, and `ops:generatedBy` naming the rule version. Never store a chain without its evidence edges — an unexplained chain is worse than no chain, because it looks authoritative.
5. Human read: during the next real incident, read the chain aloud as a hypothesis ("deploy X at 14:02, error spike at 14:07, confidence 0.73, evidence: …") and record whether it helped, hurt, or was irrelevant. That log is your calibration data.

Acceptance: one rule, one query, one real incident where you used the query instead of the three tools, and one written note on whether the chain's confidence felt right.

### Phase 4 — One agentic query with evidence attached (one evening; only after Phase 3 earned its keep)

1. One agent (LangGraph *or* Pydantic AI — pick LangGraph if you want the interrupt-based human gate as a graph node; pick Pydantic AI if you want the smallest typed loop). Not a crew. Not seven specialists. One.
2. The agent gets exactly two capabilities: (a) run a read-only SPARQL query against the pilot graph, (b) return a Pydantic-validated answer object: `{hypotheses: [{statement, confidence, evidence_uris[], sparql_used}]}`.
3. **Human-approver gate (non-negotiable, from Netflix's principles):** the agent proposes; it never writes triples, never edits the ontology, never triggers a rollback/deploy. Its output is rendered as a short report you approve, amend, or discard. If you wire LangGraph, implement this as an interrupt node; if Pydantic AI, as a manual review step before any write path exists at all (there should be no write path in Phase 4).
4. Test it against the Phase 3 incident: does the agent's top hypothesis match the chain you already computed, and does it cite the same evidence URIs? If it invents a URI, that is a failed test — fix the tool schema (e.g. require evidence URIs to come from query results, not from generation), not the prompt alone.
5. Do not add: autonomous remediation, Slack ingestion via LLM, additional specialist agents, or a second store. Each of those is a separate project with its own approval.

**What "done" looks like:** one VM (or one laptop + one small VM), a git repo with ontology + shapes + catalog + two harvesters + one correlation rule + a handful of saved queries + one evidence-citing agent, and a written note from a real incident saying the graph saved time. Anything beyond that is Phase 5, and Phase 5 starts with a decision, not a build.

---

## 7. Recommended minimal starter stack (3–5 projects)

1. **RDFLib + pySHACL (Python)** — harvesters, typed emission, Turtle archival, SHACL gate, in-process SPARQL. This is the working core; everything else is optional.
2. **Apache Jena + Fuseki (only if you need an HTTP SPARQL endpoint)** — add it when a second person or a second tool needs to query the graph over HTTP. If RDFLib in-process suffices, skip it.
3. **Pydantic (+ Pydantic AI in Phase 4)** — the structured-output layer for any LLM step, and the agent framework for Phase 4 if you choose the small-loop option.
4. **OpenTelemetry + Prometheus + Grafana** — the MELT source you probably already have or can stand up in an afternoon; the graph harvester reads deployment/incident signals from it, it does not replace it.
5. **A git-tracked YAML catalog** — not a project, but the most important "component": the identity gate everything else depends on.

Explicitly **not** in the starter stack: Backstage (graduate to it), TerminusDB (wrong query language for this contract), Neo4j/JanusGraph/Kuzu (LPG, not RDF), Blazegraph (archived), Virtuoso (overkill + GPLv2), a redb-based home-built store (you would be rebuilding QuipuDB), and any "RCA engine" product (none verified as equivalent — build the one rule).

## 8. Biggest gap

**There is no open-source Netflix correlation engine, and no open-source AutoRCA.** The store, the ontology tooling, the catalog, the MELT stack, and the agent frameworks all have credible OSS answers. The part that turns a graph *into* ranked, evidence-backed causal hypotheses — with tuned priors, a calibrated threshold, and a track record on real incidents — is the part you have to build and calibrate yourself, one rule at a time, against your own incidents. That is also, not coincidentally, the part where Netflix's scale gave it the most training data. A pilot should therefore treat correlation as a *hypothesis log with evidence*, not as an oracle, and should measure it the way Netflix implies: did the ranked hypothesis, with its evidence attached, make the human's investigation faster or more accurate? If the answer stays "no" after three real incidents, the graph is still useful as a single-query lookup — and that alone justifies Phases 0–2.

---

## 9. Open questions (to resolve before or during the pilot)

1. **Team representation:** literal string (`"Team Bedrock"`) vs `ops:Team` node with its own URI? The post's example uses a literal for `ownedBy`; a node is better for renames (one rename, one triple change) but adds a join. Decide in Phase 1 and do not mix both.
2. **Environment vocabulary:** is `deployedIn` a region (`us-east-1`), an environment (`prod`), or both (two properties)? Netflix's example conflates them; the pilot should separate them before the first incident makes the ambiguity expensive.
3. **Incident source of truth:** which tracker, and does it have an API, or is Phase 2 incidents JSON hand-written for longer than planned? Hand-written is fine — but name the migration trigger.
4. **Backstage graduation trigger:** at what service/team count does the YAML catalog get replaced? Write the number down now so the migration is a decision, not drift.
5. **Correlation calibration:** after how many incidents, and with what hit/miss log, do you move the 0.6 threshold or the 10-minute window? Netflix's parameters are a starting point, not yours.
6. **Licence re-checks before adoption:** pySHACL's licence file, Prometheus's licence, Protégé's current release, JanusGraph's current release, and the canonical Backstage repo org — all flagged NOT VERIFIED above and all cheap to check at install time.
7. **Fuseki vs Oxigraph for the HTTP endpoint (if needed):** Jena is mature and JVM-heavy; Oxigraph is Rust-native and 0.x. The pilot's tiebreaker should be "which one did I actually get running in an hour", not benchmark claims.
8. **What counts as "reasoning" worth storing?** From the next real incident, write the 2–3 triples by hand first. If hand-writing feels pointless, the LLM-enrichment pipeline would have been pointless too — and cheaper to learn that way.

---

## Sources consulted (primary first)

- Netflix TechBlog post (the subject of this report): https://netflixtechblog.com/ontology-driven-observability-building-an-end-to-end-knowledge-graph-at-netflix-scale-421392cf5adf
- W3C SHACL Recommendation (2017), as cited by pySHACL: https://www.w3.org/TR/shacl/
- W3C SHACL 1.2 Core Working Draft: https://www.w3.org/TR/shacl12-core/
- Apache Jena TDB2 docs: https://jena.apache.org/documentation/tdb2/
- Apache Jena SHACL docs: https://jena.apache.org/documentation/shacl/
- Apache Jena Fuseki quickstart (staged mirror; prefer jena.apache.org): https://jena.staged.apache.org/documentation/fuseki2/fuseki-quick-start.html
- RDFLib docs index: https://github.com/rdflib/rdflib/blob/HEAD/docs/index.md ; project home: https://rdflib.dev/
- pySHACL README: https://github.com/rdflib/pyshacl/blob/HEAD/README.md
- Oxigraph README: https://github.com/oxigraph/oxigraph/blob/main/README.md
- TerminusDB README (fetched 4 Nov 2026): https://github.com/terminusdb/terminusdb/blob/HEAD/README.md
- Virtuoso Open Source README: https://github.com/openlink/virtuoso-opensource/blob/HEAD/README.md
- Blazegraph organisation (archived 23 Mar 2026): https://github.com/blazegraph
- Backstage README: https://github.com/spotify/backstage
- Backstage, Life of an Entity: https://backstage.io/docs/features/software-catalog/life-of-an-entity/
- Backstage CLI commands: https://backstage.io/docs/next/tooling/cli/commands/
- OpenTelemetry service semantic conventions: https://opentelemetry.io/docs/specs/semconv/resource/service/
- Grafana Tempo OSS page: https://grafana.com/oss/tempo/?pg=grafana-loki-tempo-relicensing-to-agplv3&plcmt=in-text
- Loki README (pinned commit view): https://github.com/grafana/loki/tree/05176e445b90597379c268e799b0fb86b8629b9e
- Pydantic AI structured-output example: https://pydantic.dev/docs/validation/dev/examples/pydantic_ai/
- Pydantic AI home / licence statement: https://pydantic.dev/pydantic-ai
- LangGraph home: https://www.langchain.com/langgraph
- Netflix Open Source centre: https://netflix.github.io/
- Netflix Atlas contributing guide: https://raw.githubusercontent.com/Netflix/atlas/main/CONTRIBUTING.md
- ClickStack README: https://github.com/clickhouse/clickstack/blob/HEAD/README.md
- Neo4j operations manual, editions (GPLv3 CE): https://Neo4J.com/docs/operations-manual/5/introduction/
- WebProtégé wiki: https://protegewiki.stanford.edu/wiki/WebProtege
- redb README (via mirror; verify against upstream `cberner/redb`): https://raw.githubusercontent.com/Kerollmops/redb/master/README.md

*Secondary sources used only where flagged in the table/notes (version dates for Protégé, TerminusDB, Virtuoso, CrewAI, Outlines, Jaeger v1 EOL, Kuzu/Blazegraph archival context, redb commit date). No secondary write-up was used as the sole basis for a licence or capability claim without a flag.*
