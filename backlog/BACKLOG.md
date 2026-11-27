# Beads Backlog Index

This index maps every roadmap ID to its beads ID. The live beads database is created from `beads-graph.json`; `.beads/issues.jsonl` is the exported interchange record.

Total beads: **126**. Blocking edges: **166**. Traceability edges: **60**.

## Stages

- `S0` → `ops-s0` — Stage 0 — Identity catalog and frozen conventions
- `S1` → `ops-s1` — Stage 1 — Minimal ontology and SHACL shapes
- `S2` → `ops-s2` — Stage 2 — Harvesters, SHACL gate, Turtle archival
- `S3` → `ops-s3` — Stage 3 — One query that replaces a 3-tool lookup, one correlation rule
- `S4` → `ops-s4` — Stage 4 — One evidence-citing agent behind the human-approver gate
- `S5` → `ops-s5` — Stage 5 — Scale options (post-pilot, feature-level only until a stage becomes 'next')

## Traceability

| Feature | Stage | Capabilities | Behaviours | Functions/tasks | Delivery | ACs | Tests | Gate | Outcome |
|---|---|---|---|---|---|---|---|---|---|
| `F-01` → `ops-f01` | S0 | C-06 | UC-01 | FN-01, FN-02, FN-03 | PR-01 | AC-01 | T-01 | G-01 | A service can be added through one catalog change and immediately resolve to a stable identity. |
| `F-02` → `ops-f02` | S0 | C-06, C-01 | UC-08 | FN-03 | PR-01 | AC-17 | T-17 | G-01 | Every harvester obtains entity identity from one audited URI builder; no component invents its own spelling. |
| `F-03` → `ops-f03` | S0 | C-06 | UC-02 | FN-03, FN-04 | PR-01 | AC-02 | T-02 | G-01 | Unknown names produce no graph fact and leave an actionable rejection record. |
| `F-04` → `ops-f04` | S0 | C-03, C-08 | UC-09 | FN-05 | PR-02 | AC-03 | T-03 | G-01 | No pilot component is adopted while its licence remains unverified. |
| `F-05` → `ops-f05` | S1 | C-01 | UC-10 | FN-07 | PR-03 | AC-04, AC-05, AC-06, AC-07, AC-18, AC-19 | T-04, T-05, T-06, T-07, T-18, T-19 | G-02 | Applications, deployments, incidents, teams, and dependencies share one explicit operational vocabulary. |
| `F-06` → `ops-f06` | S1 | C-01, C-03 | UC-10 | FN-07 | PR-03 | AC-04, AC-05, AC-06, AC-07, AC-18, AC-19 | T-04, T-05, T-06, T-07, T-18, T-19 | G-02 | Malformed applications and incidents fail validation with the violated shape named. |
| `F-07` → `ops-f07` | S1 | C-01, C-10 | UC-10 | FN-07 | PR-03 | AC-04, AC-05, AC-06, AC-07, AC-18, AC-19 | T-04, T-05, T-06, T-07, T-18, T-19 | G-02 | Dependency growth stays bounded and every dropped excess edge is visible in the log. |
| `F-08` → `ops-f08` | S1 | C-03, C-04 | UC-10 | FN-07 | PR-04 | AC-04, AC-05, AC-06, AC-07, AC-18, AC-19 | T-04, T-05, T-06, T-07, T-18, T-19 | G-02 | A non-conforming ontology change cannot merge unnoticed. |
| `F-09` → `ops-f09` | S2 | C-10, C-02, C-06 | UC-02, UC-03 | Feature bead | PR-05 | AC-02, AC-08, AC-09 | T-02, T-08, T-09 | G-03 | A release event becomes a typed deployment connected to its application, commit, environment, and time. |
| `F-10` → `ops-f10` | S2 | C-03, C-02 | UC-03 | Feature bead | PR-05 | AC-08, AC-09 | T-08, T-09 | G-03 | Only SHACL-conforming harvests load, and every accepted harvest remains diffable as Turtle. |
| `F-11` → `ops-f11` | S2 | C-10, C-06 | UC-04 | Feature bead | PR-06 | AC-10 | T-10 | G-03 | Incident facts and human reasoning are captured together without silent loss. |
| `F-12` → `ops-f12` | S2 | C-10 | UC-11 | Feature bead | PR-05 | AC-16 | T-16 | G-03 | A slow or unavailable source degrades a harvest visibly instead of blocking or corrupting it. |
| `F-13` → `ops-f13` | S3 | C-01, C-02 | UC-05 | Feature bead | PR-07 | AC-11 | T-11 | G-04 | The operator answers the pilot incident question in one saved query instead of three tool lookups. |
| `F-14` → `ops-f14` | S3 | C-11 | UC-06 | Feature bead | PR-08 | AC-12, AC-13 | T-12, T-13 | G-04 | A qualifying deployment-to-signal pair becomes a confidence-scored chain with inspectable evidence. |
| `F-15` → `ops-f15` | S3 | C-11 | UC-06 | Feature bead | PR-08 | AC-12, AC-13 | T-12, T-13 | G-04 | The first real incidents show whether correlation helped, hurt, or was irrelevant, and whether confidence was calibrated. |
| `F-16` → `ops-f16` | S4 | C-13, C-09 | UC-07 | Feature bead | PR-09 | AC-14, AC-15 | T-14, T-15 | G-05 | The agent returns a schema-valid root-cause answer using only its read-only SPARQL capability and declared context plan. |
| `F-17` → `ops-f17` | S4 | C-13 | UC-07 | Feature bead | PR-09 | AC-14, AC-15 | T-14, T-15 | G-05 | Every agent finding is traceable to graph evidence; invented or uncited evidence is discarded. |
| `F-18` → `ops-f18` | S4 | C-14, C-13 | UC-07 | Feature bead | PR-09 | AC-14, AC-15 | T-14, T-15 | G-05 | No agent output changes operational state without a recorded human decision. |
| `F-19` → `ops-f19` | S5 | C-04, C-05 | Deferred | Feature bead | PR-10 | Deferred at G-06 | Deferred at G-06 | G-06 | A second consumer can query over HTTP only after a real multi-consumer need is demonstrated. |
| `F-20` → `ops-f20` | S5 | C-07, C-06 | Deferred | Feature bead | PR-10 | Deferred at G-06 | Deferred at G-06 | G-06 | Catalog ownership moves to Backstage only when scale or browsing demand makes YAML the limiting factor. |
| `F-21` → `ops-f21` | S5 | C-08, C-10 | Deferred | Feature bead | PR-10 | Deferred at G-06 | Deferred at G-06 | G-06 | New signal types enter only when a correlation need cannot be met by existing signals. |
| `F-22` → `ops-f22` | S5 | C-13, C-14 | Deferred | Feature bead | PR-10 | Deferred at G-06 | Deferred at G-06 | G-06 | Specialist agents are considered only after the single-agent pilot has a measured record. |

## Decisions and gates

- `R-01` → `ops-r01` — Team representation: literal string ('Team Bedrock') vs ops:Team node with its own URI?
- `R-02` → `ops-r02` — Environment vocabulary: is deployedIn a region (us-east-1), an environment (prod), or both as two properties?
- `R-03` → `ops-r03` — Incident source of truth: which tracker, does it have an API, and when does hand-written JSON stop?
- `R-04` → `ops-r04` — Backstage graduation trigger: at what service/team count does the YAML catalog get replaced?
- `R-05` → `ops-r05` — Correlation calibration: after how many incidents, and with what hit/miss log, do the 0.6 threshold or the 10-minute window move?
- `R-06` → `ops-r06` — Licence verification: pySHACL and Prometheus licences were NOT VERIFIED from primary files in the research pass
- `R-07` → `ops-r07` — HTTP endpoint (if ever needed): Jena + Fuseki (mature, JVM-heavy) vs Oxigraph (Rust-native, 0.x)?
- `R-08` → `ops-r08` — What counts as 'reasoning' worth storing from an incident?
- `R-09` → `ops-r09` — When the Stage 4 agent assembles context, what do the degradation levels (Supported / Partial / Unsupported) mean — specifically, can an empty context plan ever count as Supported?
- `R-10` → `ops-r10` — If fuzzy entity resolution is added to the enrichers (assessment S-03), what similarity threshold/margin must a candidate name match clear, and who accepts a fuzzy match into the catalog?
- `R-11` → `ops-r11` — If incident narrative is stored in a dedicated NeuroStrata namespace beside the RDF graph (assessment S-05/S-09), what are the namespace name, the record split, retention, and naming rules?
- `G-01` → `ops-g01` — Identity gate (S0)
- `G-02` → `ops-g02` — Ontology gate (S1)
- `G-03` → `ops-g03` — Harvest gate (S2)
- `G-04` → `ops-g04` — Payoff gate (S3)
- `G-05` → `ops-g05` — Agent gate (S4)
- `G-06` → `ops-g06` — Scale decision gate (not a build gate) (S5)

## Working the backlog

```bash
bd ready
bd blocked
bd show <bead-id>
bd graph
```

Stage 0 is the only stage with a full function/task decomposition. Stage 1 has a module-level task. Later work is held at feature level until its stage becomes next, matching the roadmap's depth-grading rule.

---

Authored by Musebot-Astro.
