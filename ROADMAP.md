# Ontology-Driven Observability — Refined Product Roadmap

Execution roadmap version **2.0**, built from traceability matrix **v1.3** without changing its IDs or decided values.

## Product outcome

Turn fragmented deployment, incident, ownership, and telemetry records into a validated operational knowledge graph that can answer one real incident question and support one bounded, evidence-citing agent.

## Scope

### In scope

- A git-backed authoritative service catalog and frozen URI scheme.
- A five-class RDF ontology with SHACL validation and ontology CI.
- Deployment and hand-written incident harvesters with fail-closed loading and Turtle archives.
- One saved SPARQL query that replaces a three-tool incident lookup.
- One deterministic correlation rule with evidence edges and a calibration log.
- One read-only, evidence-citing agent behind a human-approver gate.
- Trigger-based NeuroStrata narrative and recall integration, only under the v1.3 rulings and gates.

### Out of scope

- An off-the-shelf correlation or AutoRCA engine; none was verified as an equivalent capability.
- A general-purpose graph platform, multi-tenant service, or public SPARQL endpoint in the pilot.
- Autonomous remediation, deployment, rollback, ontology editing, or triple writes by an agent.
- Backstage, extra signal harvesters, an HTTP endpoint, or multi-specialist agents before their Stage 5 triggers fire.
- Deep NeuroStrata integration or NeuroStrata as the system of record for graph facts.
- Letting embeddings, similarity scores, or generated text mint identities, edges, severities, or confidence values.

## Success measures

- Zero graph facts are minted for unknown catalog identities.
- Two identical harvest runs produce identical triple sets.
- The saved SPARQL query replaces all three manual lookups in a real or replayed incident and matches a manual spot-check.
- Every retained correlation chain carries evidence edges and a rule version.
- Every agent hypothesis cites at least one URI that resolves in the graph.
- No agent action changes state without recorded human approval.

## Stage roadmap

### Stage 0 — Identity catalog and frozen conventions

**Outcome:** A trusted identity foundation: every pilot service has one canonical name and URI, unknown identities fail closed, and the decisions that shape the ontology are recorded.

**Features:** F-01, F-02, F-03, F-04

**Exit gate:** G-01 — Identity gate (L2 (identity-bearing AC-02))

**Ruling dependency:** None.

### Stage 1 — Minimal ontology and SHACL shapes

**Outcome:** A machine-checkable ontology contract: the five-class model and SHACL shapes reject malformed operational facts before they can enter the graph.

**Features:** F-05, F-06, F-07, F-08

**Exit gate:** G-02 — Ontology gate (L2 (fail-closed validation AC-05))

**Ruling dependency:** R-01, R-02 (drafted against the recommended defaults in the briefs; ACs activate only when G-01 records the owner's ruling — no silent assumption)

### Stage 2 — Harvesters, SHACL gate, Turtle archival

**Outcome:** A repeatable harvest pipeline: deployments and incidents become typed, validated, idempotent Turtle archives instead of disconnected tool records.

**Features:** F-09, F-10, F-11, F-12

**Exit gate:** G-03 — Harvest gate (L2 (fail-closed load AC-09))

**Ruling dependency:** R-03 (F-11 detail only)

### Stage 3 — One query that replaces a 3-tool lookup, one correlation rule

**Outcome:** A demonstrated operational payoff: one saved query replaces three manual lookups and one deterministic rule produces evidence-backed correlation hypotheses.

**Features:** F-13, F-14, F-15

**Exit gate:** G-04 — Payoff gate (L3 (field/pilot evidence))

**Ruling dependency:** R-05 (calibration values only; starting values copied from source); R-01, R-02 (via F-13)

### Stage 4 — One evidence-citing agent behind the human-approver gate

**Outcome:** A bounded agent pilot: one read-only agent answers with ranked, evidence-citing hypotheses and cannot write, deploy, or remediate without human approval.

**Features:** F-16, F-17, F-18

**Exit gate:** G-05 — Agent gate (L2 (evidence and safety ACs))

**Ruling dependency:** R-09 (binds F-16 and AC-14 at Stage 4 design time; does not block F-17 or F-18)

### Stage 5 — Scale options (post-pilot, feature-level only until a stage becomes 'next')

**Outcome:** Evidence-led scale options: an HTTP endpoint, Backstage, extra signals, or multiple specialists are adopted only when a named trigger proves the pilot needs them.

**Features:** F-19, F-20, F-21, F-22

**Exit gate:** G-06 — Scale decision gate (not a build gate) (n/a — decision on named evidence)

**Ruling dependency:** R-04, R-07

## Traceability contract

Every feature traces to a capability, behaviour, outcome, delivery slice, and gate. Features outside Stage 5 also trace to acceptance criteria and a named test/eval. Stage 5 features intentionally stop at feature level until G-06; inventing their criteria now would be false precision.

The machine-readable record is `data/execution-matrix-v2.0.json`. The beads graph is `backlog/beads-graph.json`, and the source-to-bead index is `backlog/BACKLOG.md`.

## Decisions that control the critical path

- **R-01:** Team representation: literal string ('Team Bedrock') vs ops:Team node with its own URI? Recommendation: Team node — the source already models ops:Team as one of the five classes, and renames are exactly the identity pain this product exists to remove
- **R-02:** Environment vocabulary: is deployedIn a region (us-east-1), an environment (prod), or both as two properties? Recommendation: Two properties — the source flags the conflation as an ambiguity to separate before the first incident makes it expensive
- **R-06:** Licence verification: pySHACL and Prometheus licences were NOT VERIFIED from primary files in the research pass Recommendation: Close it in S0 — it is a half-hour read of two licence files, and adopting first is how unverified claims harden into facts
- **R-09:** When the Stage 4 agent assembles context, what do the degradation levels (Supported / Partial / Unsupported) mean — specifically, can an empty context plan ever count as Supported? Recommendation: Pin to the upstream empty-case rule, cited against the upstream/develop conflict (architect assessment §1.6/F10): the no-evidence case must never read as Supported. The ContextService contract furniture is adopted as a PATTERN only (assessment S-02) — no runtime dependency on either branch.

## Negative space

The roadmap records 16 considered-and-killed options, including an off-the-shelf AutoRCA assumption, labelled-property-graph stores, literal ContextService reuse, deep NeuroStrata integration, and NeuroStrata as system of record. They remain in the execution matrix so the decisions are not reopened by accident.

---

Authored by Musebot-Astro.
