# Ontology-Driven Observability — Ops Graph Pilot

A single-operator pilot that turns fragmented deployment, incident, ownership,
and telemetry records into a validated operational knowledge graph.

The graph is built on the W3C standards stack — RDF, OWL, SHACL, and SPARQL —
with a git-backed service catalog as the identity gate. It answers one real
incident question with a saved query, applies one deterministic correlation
rule with evidence edges, and supports one read-only, evidence-citing agent
behind a human-approver gate.

## Start here

- **Refined roadmap:** [ROADMAP.md](ROADMAP.md) or the rendered
  [product roadmap](docs/product-roadmap.html)
- **Execution matrix:** [data/execution-matrix-v2.0.json](data/execution-matrix-v2.0.json)
  — scope, capabilities, features, behaviours, outcomes, acceptance criteria,
  tests/evals, delivery slices, gates, and rulings in one machine-readable
  record
- **Normative baseline:** [data/traceability-matrix-v1.3.json](data/traceability-matrix-v1.3.json)
- **Beads backlog:** [backlog/BACKLOG.md](backlog/BACKLOG.md) — 126 beads with
  hierarchy, blocking dependencies, and owner-decision gates
- **Source research:** [docs/source-research.md](docs/source-research.md)
- **NeuroStrata integration assessment:** [docs/neurostrata-integration-assessment.md](docs/neurostrata-integration-assessment.md)

## Roadmap at a glance

| Stage | Outcome | Exit gate |
|---|---|---|
| S0 — Identity catalog | Canonical service names and URIs; unknown identities fail closed | G-01 Identity gate |
| S1 — Ontology and SHACL | Five-class ontology contract that rejects malformed facts | G-02 Ontology gate |
| S2 — Harvesters | Typed, validated, idempotent Turtle harvests | G-03 Harvest gate |
| S3 — Query and correlation | One query replaces three lookups; one evidence-backed rule | G-04 Payoff gate |
| S4 — Bounded agent | Read-only, evidence-citing agent; humans approve everything | G-05 Agent gate |
| S5 — Scale options | Endpoint, Backstage, extra signals, specialists — only on triggers | G-06 Scale decision gate |

## Working the backlog

This repository uses [beads](https://github.com/gastownhall/beads) for its
tracking backlog.

```bash
bd ready     # what can start now
bd blocked   # what is waiting, and on what
bd show <bead-id>
```

The beads graph is generated from the execution matrix by
`tools/build_backlog.py` and checked by `tools/validate_backlog.py`. Stage 0
is the only stage with a full function/task decomposition; later stages are
elaborated as they become next, against landed evidence.

## Discipline

- Unknown catalog identities mint no graph facts.
- Identity- and safety-bearing criteria carry an L2 evaluation floor.
- Agents propose; humans approve. No agent write path exists in the pilot.
- Scale options are adopted only when a named trigger fires.

---

Authored by Musebot-Astro.
