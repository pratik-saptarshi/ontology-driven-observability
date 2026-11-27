#!/usr/bin/env python3
"""Build the v2.0 execution matrix, refined roadmap, and beads graph.

The v1.3 traceability matrix is the normative baseline. This builder adds the
execution layer the owner requested -- scope, outcomes, behaviours, tests,
delivery slices, and a beads mapping -- without silently changing source IDs
or decided values.
"""
import copy
import html
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "data" / "traceability-matrix-v1.3.json"
EXECUTION = ROOT / "data" / "execution-matrix-v2.0.json"
GRAPH = ROOT / "backlog" / "beads-graph.json"
BACKLOG_MD = ROOT / "backlog" / "BACKLOG.md"
ROADMAP_MD = ROOT / "ROADMAP.md"
ROADMAP_HTML = ROOT / "docs" / "product-roadmap.html"

STAGE_OUTCOMES = {
    "S0": "A trusted identity foundation: every pilot service has one canonical name and URI, unknown identities fail closed, and the decisions that shape the ontology are recorded.",
    "S1": "A machine-checkable ontology contract: the five-class model and SHACL shapes reject malformed operational facts before they can enter the graph.",
    "S2": "A repeatable harvest pipeline: deployments and incidents become typed, validated, idempotent Turtle archives instead of disconnected tool records.",
    "S3": "A demonstrated operational payoff: one saved query replaces three manual lookups and one deterministic rule produces evidence-backed correlation hypotheses.",
    "S4": "A bounded agent pilot: one read-only agent answers with ranked, evidence-citing hypotheses and cannot write, deploy, or remediate without human approval.",
    "S5": "Evidence-led scale options: an HTTP endpoint, Backstage, extra signals, or multiple specialists are adopted only when a named trigger proves the pilot needs them.",
}

FEATURE_OUTCOMES = {
    "F-01": "A service can be added through one catalog change and immediately resolve to a stable identity.",
    "F-02": "Every harvester obtains entity identity from one audited URI builder; no component invents its own spelling.",
    "F-03": "Unknown names produce no graph fact and leave an actionable rejection record.",
    "F-04": "No pilot component is adopted while its licence remains unverified.",
    "F-05": "Applications, deployments, incidents, teams, and dependencies share one explicit operational vocabulary.",
    "F-06": "Malformed applications and incidents fail validation with the violated shape named.",
    "F-07": "Dependency growth stays bounded and every dropped excess edge is visible in the log.",
    "F-08": "A non-conforming ontology change cannot merge unnoticed.",
    "F-09": "A release event becomes a typed deployment connected to its application, commit, environment, and time.",
    "F-10": "Only SHACL-conforming harvests load, and every accepted harvest remains diffable as Turtle.",
    "F-11": "Incident facts and human reasoning are captured together without silent loss.",
    "F-12": "A slow or unavailable source degrades a harvest visibly instead of blocking or corrupting it.",
    "F-13": "The operator answers the pilot incident question in one saved query instead of three tool lookups.",
    "F-14": "A qualifying deployment-to-signal pair becomes a confidence-scored chain with inspectable evidence.",
    "F-15": "The first real incidents show whether correlation helped, hurt, or was irrelevant, and whether confidence was calibrated.",
    "F-16": "The agent returns a schema-valid root-cause answer using only its read-only SPARQL capability and declared context plan.",
    "F-17": "Every agent finding is traceable to graph evidence; invented or uncited evidence is discarded.",
    "F-18": "No agent output changes operational state without a recorded human decision.",
    "F-19": "A second consumer can query over HTTP only after a real multi-consumer need is demonstrated.",
    "F-20": "Catalog ownership moves to Backstage only when scale or browsing demand makes YAML the limiting factor.",
    "F-21": "New signal types enter only when a correlation need cannot be met by existing signals.",
    "F-22": "Specialist agents are considered only after the single-agent pilot has a measured record.",
}

ACTORS = {
    "UC-01": "Operator",
    "UC-02": "Harvester",
    "UC-03": "Deployment harvester",
    "UC-04": "Operator and incident harvester",
    "UC-05": "Operator",
    "UC-06": "Correlation rule",
    "UC-07": "Operator and single agent",
    "UC-08": "Harvester",
    "UC-09": "Operator",
    "UC-10": "Reviewer",
    "UC-11": "Harvester",
}

TEST_TYPES = {
    "AC-01": "Conformance test",
    "AC-02": "Mutation and fail-closed test",
    "AC-03": "Primary-source evidence review",
    "AC-04": "SHACL conformance test",
    "AC-05": "Negative-fixture validation test",
    "AC-06": "Boundary integration test",
    "AC-07": "CI integration test",
    "AC-08": "Replay and idempotency test",
    "AC-09": "Fail-closed recovery drill",
    "AC-10": "Data-loss conformance test",
    "AC-11": "Field pilot evaluation",
    "AC-12": "Temporal integration test",
    "AC-13": "Field calibration review",
    "AC-14": "Evidence-resolution adversarial test",
    "AC-15": "No-write-path adversarial test",
    "AC-16": "Degradation integration test",
    "AC-17": "URI mutation test",
    "AC-18": "Negative-fixture validation test",
    "AC-19": "Negative-fixture validation test",
}

SCOPE = {
    "product_outcome": "Turn fragmented deployment, incident, ownership, and telemetry records into a validated operational knowledge graph that can answer one real incident question and support one bounded, evidence-citing agent.",
    "primary_user": "A single operator running a small pilot estate of roughly three to eight services.",
    "in_scope": [
        "A git-backed authoritative service catalog and frozen URI scheme.",
        "A five-class RDF ontology with SHACL validation and ontology CI.",
        "Deployment and hand-written incident harvesters with fail-closed loading and Turtle archives.",
        "One saved SPARQL query that replaces a three-tool incident lookup.",
        "One deterministic correlation rule with evidence edges and a calibration log.",
        "One read-only, evidence-citing agent behind a human-approver gate.",
        "Trigger-based NeuroStrata narrative and recall integration, only under the v1.3 rulings and gates.",
    ],
    "out_of_scope": [
        "An off-the-shelf correlation or AutoRCA engine; none was verified as an equivalent capability.",
        "A general-purpose graph platform, multi-tenant service, or public SPARQL endpoint in the pilot.",
        "Autonomous remediation, deployment, rollback, ontology editing, or triple writes by an agent.",
        "Backstage, extra signal harvesters, an HTTP endpoint, or multi-specialist agents before their Stage 5 triggers fire.",
        "Deep NeuroStrata integration or NeuroStrata as the system of record for graph facts.",
        "Letting embeddings, similarity scores, or generated text mint identities, edges, severities, or confidence values.",
    ],
    "success_measures": [
        "Zero graph facts are minted for unknown catalog identities.",
        "Two identical harvest runs produce identical triple sets.",
        "The saved SPARQL query replaces all three manual lookups in a real or replayed incident and matches a manual spot-check.",
        "Every retained correlation chain carries evidence edges and a rule version.",
        "Every agent hypothesis cites at least one URI that resolves in the graph.",
        "No agent action changes state without recorded human approval.",
    ],
    "constraints": [
        "Stage order is dependency order; a later stage does not start merely because its technology is available.",
        "Identity- and safety-bearing criteria carry an L2 evaluation floor.",
        "Stage 5 remains feature-level until a trigger fires and the stage is re-elaborated against landed evidence.",
        "The RDF graph is the record for operational facts; any future NeuroStrata namespace is narrative only and rebuildable.",
    ],
}


def bead_id(source_id):
    if source_id == "PRODUCT":
        return "ops-product"
    return "ops-" + source_id.lower().replace("-", "")


def parse_ids(text):
    if not text:
        return []
    return re.findall(r"\b[RCFG]-\d{2}\b|\bUC-\d{2}\b|\bAC-\d{2}\b|\bFN-\d{2}\b|\bPR-\d{2}\b", str(text))


def clean(text):
    return str(text).replace("Neo's", "the owner's").replace('"ruling_owner": "Neo"', '"ruling_owner": "owner"').replace("assessment SS1.6/F10", "assessment \u00a71.6/F10").replace("SS1.2/F10", "\u00a71.2/F10")


def main():
    matrix = json.loads(BASELINE.read_text())
    matrix = json.loads(clean(json.dumps(matrix)))
    stages = {s["id"]: s for s in matrix["stages"]}
    caps = {c["id"]: c for c in matrix["capabilities"]}
    feats = {f["id"]: f for f in matrix["features"]}
    ucs = {u["id"]: u for u in matrix["use_cases"]}
    acs = {a["id"]: a for a in matrix["acceptance_criteria"]}
    gates = {g["id"]: g for g in matrix["gates"]}
    rulings = {r["id"]: r for r in matrix["rulings"]}
    prs = {p["id"]: p for p in matrix["pr_slices"]}
    tasks = {}
    for t in matrix["tasks_next_stage"] + matrix["modules_stage_after_next"]:
        tasks[t["id"]] = t

    # Feature -> behaviours / criteria / tests through the source use-case map.
    feature_ucs = defaultdict(list)
    feature_acs = defaultdict(list)
    for ac in matrix["acceptance_criteria"]:
        uc = ucs[ac["use_case"]]
        for fid in uc["links"]:
            if ac["id"] not in feature_acs[fid]:
                feature_acs[fid].append(ac["id"])
            if uc["id"] not in feature_ucs[fid]:
                feature_ucs[fid].append(uc["id"])

    tests = []
    for i, ac in enumerate(matrix["acceptance_criteria"], 1):
        tid = f"T-{i:02d}"
        tests.append({
            "id": tid,
            "acceptance_criterion": ac["id"],
            "use_case": ac["use_case"],
            "type": TEST_TYPES[ac["id"]],
            "eval_level": ac["eval_level"],
            "procedure": ac["check"],
            "pass_condition": ac["check"],
            "fail_condition": ac["failure_witness"],
            "depends_on_ruling": ac.get("depends_on_ruling", ""),
            "evidence_artifact": f"Test report or recorded drill for {ac['id']} naming the fixture, command, result, and failure-witness check.",
        })
    test_by_ac = {t["acceptance_criterion"]: t["id"] for t in tests}

    behaviours = []
    for uc in matrix["use_cases"]:
        linked_acs = [a for a in matrix["acceptance_criteria"] if a["use_case"] == uc["id"]]
        behaviours.append({
            "id": uc["id"],
            "title": uc["title"],
            "actor": ACTORS[uc["id"]],
            "features": uc["links"],
            "preconditions": "The linked features and their stage dependencies are available; any ruling named by a linked acceptance criterion has been recorded.",
            "main_flow": uc["title"] + ".",
            "failure_flows": [a["failure_witness"] for a in linked_acs],
            "observable_outcome": uc["title"] + ".",
            "acceptance_criteria": [a["id"] for a in linked_acs],
            "tests": [test_by_ac[a["id"]] for a in linked_acs],
        })

    enriched_features = []
    for f in matrix["features"]:
        row = copy.deepcopy(f)
        row["outcome"] = FEATURE_OUTCOMES[f["id"]]
        row["behaviours"] = feature_ucs[f["id"]]
        row["acceptance_criteria"] = feature_acs[f["id"]]
        row["tests"] = [test_by_ac[a] for a in feature_acs[f["id"]]]
        row["delivery_slices"] = [p["id"] for p in matrix["pr_slices"] if f["id"] in p["covers"]]
        row["function_tasks"] = [t for t in tasks if f["id"] in [x for fn in [tasks[t]] for x in fn.get("links", [])]] if False else []
        row["verification_mode"] = "Acceptance criteria and tests linked below." if feature_acs[f["id"]] else "Deferred: Stage 5 is feature-level only. A trigger ruling at G-06 and fresh acceptance criteria and tests are required before implementation."
        enriched_features.append(row)
    # Function tasks link criteria, not features directly; map through AC -> UC -> features.
    ac_to_features = {}
    for ac in matrix["acceptance_criteria"]:
        ac_to_features[ac["id"]] = ucs[ac["use_case"]]["links"]
    for row in enriched_features:
        row["function_tasks"] = [tid for tid, t in tasks.items() if t.get("stage") == row["stage"] and row["id"] in {fid for acid in t.get("links", []) for fid in ac_to_features.get(acid, [])}]

    enriched_stages = []
    for s in matrix["stages"]:
        row = copy.deepcopy(s)
        row["outcome"] = STAGE_OUTCOMES[s["id"]]
        row["gate_detail"] = gates[s["gate"]]
        row["blocked_on_ruling"] = bool(s.get("depends_on_ruling"))
        if s["id"] == "S4":
            row["depends_on_ruling"] = "R-09 (binds F-16 and AC-14 at Stage 4 design time; does not block F-17 or F-18)"
            row["blocked_on_ruling"] = False
            row["rollup_note"] = "Stage rollup corrected in v2.0: the v1.3 stage row named no ruling, but F-16, AC-14, T-14, and G-05 evidence all name R-09."
        enriched_stages.append(row)

    traceability = []
    for f in enriched_features:
        traceability.append({
            "feature": f["id"],
            "stage": f["stage"],
            "capabilities": f["links"],
            "behaviours": f["behaviours"],
            "function_tasks": f["function_tasks"],
            "delivery_slices": f["delivery_slices"],
            "acceptance_criteria": f["acceptance_criteria"],
            "tests": f["tests"],
            "gate": stages[f["stage"]]["gate"],
            "depends_on_ruling": f.get("depends_on_ruling", ""),
            "outcome": f["outcome"],
        })

    execution = {
        "product": matrix["product"],
        "execution_matrix_version": "2.0",
        "baseline_matrix_version": matrix["matrix_version"],
        "generated": "2026-11-27",
        "method": "v1.3 product-roadmapping traceability matrix refined with scope, outcomes, behaviours, explicit tests/evals, delivery slices, and a beads execution graph.",
        "scope": SCOPE,
        "stages": enriched_stages,
        "capabilities": matrix["capabilities"],
        "features": enriched_features,
        "behaviours": behaviours,
        "acceptance_criteria": matrix["acceptance_criteria"],
        "tests": tests,
        "function_tasks": matrix["tasks_next_stage"] + matrix["modules_stage_after_next"],
        "delivery_slices": matrix["pr_slices"],
        "gates": matrix["gates"],
        "rulings": matrix["rulings"],
        "considered_and_killed": matrix["considered_and_killed"],
        "disagreement_log": matrix["disagreement_log"] + [{
            "id": "D-07",
            "entry": "Execution refinement v2.0 (2026-11-27, owner-directed): the v1.3 matrix is preserved as the normative baseline and extended with explicit scope, stage and feature outcomes, behaviour records derived from UC-01..UC-11, a named test/eval record T-01..T-19 for every AC, delivery-slice mapping, and a beads graph. Stage 5 features deliberately receive no invented acceptance criteria; their verification mode is a G-06 trigger ruling followed by re-elaboration. No v1.3 ID, decided value, or kill disposition was changed.",
        }],
        "traceability": traceability,
        "sources": matrix["sources"],
    }
    EXECUTION.write_text(json.dumps(execution, indent=1, ensure_ascii=False) + "\n")

    # ---- Beads graph ----
    nodes = []
    edges = []

    def node(key, sid, title, typ, parent=None, priority=2, status="open", labels=None,
             description="", acceptance="", design="", metadata=None):
        n = {
            "key": key,
            "id": bead_id(sid),
            "title": title,
            "type": typ,
            "priority": priority,
            "status": status,
            "description": description,
            "acceptance_criteria": acceptance,
            "labels": sorted(set(labels or [])),
            "external_ref": f"traceability:{sid}",
            "metadata": metadata or {"source_id": sid},
        }
        if parent:
            n["parent_key"] = parent
        if design:
            n["design"] = design
        nodes.append(n)
        return key

    def edge(frm, to, typ="blocks"):
        e = {"from_key": frm, "to_key": to, "type": typ}
        if e not in edges:
            edges.append(e)

    def section(title, body):
        return f"## {title}\n{body}".strip()

    product_key = node(
        "product", "PRODUCT", "Ontology-Driven Observability — single-operator pilot",
        "epic", priority=1, labels=["product", "roadmap", "ops-graph"],
        description=section("Outcome", SCOPE["product_outcome"]) + "\n\n" + section("Scope rule", "The pilot succeeds by proving identity, validation, harvest, query, correlation, and bounded-agent value in stage order. Scale options remain trigger-based."),
        acceptance="All stage gates G-01 through G-05 are ruled on named evidence, and any Stage 5 work has a separate G-06 trigger ruling.",
        metadata={"source_id": "PRODUCT", "execution_matrix_version": "2.0"},
    )

    stage_keys = {}
    for s in enriched_stages:
        sid = s["id"]
        key = f"stage-{sid.lower()}"
        stage_keys[sid] = key
        node(key, sid, s["name"], "epic", parent=product_key,
             priority=1 if sid in ("S0", "S1") else 2 if sid != "S5" else 3,
             status="deferred" if sid == "S5" else "open",
             labels=["stage", sid.lower(), "roadmap"],
             description=section("Outcome", s["outcome"]) + "\n\n" + section("Source phase", s["source_phase"]) + "\n\n" + section("Features", ", ".join(s["features"])) + "\n\n" + section("Ruling dependency", s.get("depends_on_ruling") or "None."),
             acceptance=f"Exit gate {s['gate']} passes on the evidence named in the gate record; no later-stage evidence is substituted.",
             metadata={"source_id": sid, "gate": s["gate"], "features": s["features"]})

    cap_keys = {}
    for c in matrix["capabilities"]:
        key = "cap-" + c["id"].lower().replace("-", "")
        cap_keys[c["id"]] = key
        node(key, c["id"], f"{c['id']} — {c['title']}", "task", parent=product_key,
             priority=2, status="deferred" if c["status"] == "UNVERIFIED" else "pinned",
             labels=["capability", c["status"].lower(), "traceability"],
             description=section("Capability", c["title"]) + "\n\n" + section("Status", c["status"]) + "\n\n" + section("Evidence", c["evidence"]) + "\n\n" + section("Use rule", "Only VERIFIED or DEFINED capabilities may seed features. UNVERIFIED capabilities are listed and never built on.") + ("\n\n" + section("Adoption gating", f"Adoption or activation of this capability is subject to {c['depends_on_ruling']}. This bead is a reference record only: it blocks nothing, and the ruling gates the adopting feature, not this record.") if c.get("depends_on_ruling") else ""),
             acceptance="The capability remains traceable to its evidence and status; a status change requires new evidence and a matrix amendment.",
             metadata={"source_id": c["id"], "status": c["status"], "evidence": c["evidence"]})

    ruling_keys = {}
    deferred_rulings = {"R-04", "R-07", "R-10", "R-11"}
    for r in matrix["rulings"]:
        key = "ruling-" + r["id"].lower().replace("-", "")
        ruling_keys[r["id"]] = key
        node(key, r["id"], f"{r['id']} — {r['question']}", "decision", parent=product_key,
             priority=0 if r["id"] in ("R-01", "R-02") else 1 if r["id"] in ("R-06", "R-09") else 2,
             status="deferred" if r["id"] in deferred_rulings else "open",
             labels=["decision", "ruling", "owner-decision"],
             description=section("Question", r["question"]) + "\n\n" + section("Options", "\n".join(f"- {o}" for o in r["options"])) + "\n\n" + section("Recommendation", r["recommendation"]) + "\n\n" + section("Cheapest test", r["cheapest_test"]) + "\n\n" + section("Status", r["status"]),
             acceptance="The owner records one option, or an explicit alternative, in the project decision record; blocked rows name this ruling until then.",
             metadata={"source_id": r["id"], "blocks": r["blocks"]})

    feature_keys = {}
    for f in enriched_features:
        key = "feature-" + f["id"].lower().replace("-", "")
        feature_keys[f["id"]] = key
        ac_text = "\n".join(f"- {a}: {acs[a]['check']}" for a in f["acceptance_criteria"]) or "No AC exists yet by design. Do not implement until G-06 and re-elaboration create ACs and tests."
        bead_title = f["title"].split(" | v1.3")[0]
        if len(bead_title) > 180:
            bead_title = bead_title[:177].rsplit(" ", 1)[0] + "..."
        node(key, f["id"], f"{f['id']} — {bead_title}", "feature", parent=stage_keys[f["stage"]],
             priority=1 if f["stage"] in ("S0", "S1") else 2 if f["stage"] != "S5" else 3,
             status="deferred" if f["stage"] == "S5" else "open",
             labels=["feature", f["stage"].lower(), "traceability"],
             description=section("Feature", f["title"]) + "\n\n" + section("Outcome", f["outcome"]) + "\n\n" + section("Capabilities", ", ".join(f["links"])) + "\n\n" + section("Behaviours", ", ".join(f["behaviours"]) or "None until Stage 5 re-elaboration.") + "\n\n" + section("Ruling dependency", f.get("depends_on_ruling") or "None.") + "\n\n" + section("Verification mode", f["verification_mode"]),
             acceptance=ac_text,
             metadata={"source_id": f["id"], "stage": f["stage"], "capabilities": f["links"], "behaviours": f["behaviours"], "acceptance_criteria": f["acceptance_criteria"], "tests": f["tests"], "delivery_slices": f["delivery_slices"]})
        for cid in f["links"]:
            edge(key, cap_keys[cid], "relates_to")

    uc_keys = {}
    for b in behaviours:
        key = "behaviour-" + b["id"].lower().replace("-", "")
        uc_keys[b["id"]] = key
        stage = feats[b["features"][0]]["stage"]
        node(key, b["id"], f"{b['id']} — {b['title']}", "story", parent=stage_keys[stage],
             priority=2, labels=["behaviour", "use-case", stage.lower()],
             description=section("Actor", b["actor"]) + "\n\n" + section("Preconditions", b["preconditions"]) + "\n\n" + section("Main flow", b["main_flow"]) + "\n\n" + section("Failure flows", "\n".join(f"- {x}" for x in b["failure_flows"]) or "- None recorded.") + "\n\n" + section("Observable outcome", b["observable_outcome"]),
             acceptance="\n".join(f"- {a}: {acs[a]['check']}" for a in b["acceptance_criteria"]),
             metadata={"source_id": b["id"], "features": b["features"], "acceptance_criteria": b["acceptance_criteria"], "tests": b["tests"]})
        primary_stage = feats[b["features"][0]]["stage"]
        for fid in b["features"]:
            if feats[fid]["stage"] <= primary_stage:
                edge(key, feature_keys[fid], "blocks")
            else:
                edge(key, feature_keys[fid], "relates_to")

    ac_keys = {}
    for a in matrix["acceptance_criteria"]:
        uc = ucs[a["use_case"]]
        primary_feature = uc["feature"]
        key = "ac-" + a["id"].lower().replace("-", "")
        ac_keys[a["id"]] = key
        node(key, a["id"], f"{a['id']} — Verify: {a['check']}", "task", parent=feature_keys[primary_feature],
             priority=1 if a["eval_level"] == "L2" else 2,
             labels=["acceptance-criterion", "eval", a["eval_level"].lower(), feats[primary_feature]["stage"].lower()],
             description=section("Criterion", a["check"]) + "\n\n" + section("Failure witness", a["failure_witness"]) + "\n\n" + section("Eval level", a["eval_level"]) + "\n\n" + section("Behaviour", a["use_case"]) + "\n\n" + section("Ruling dependency", a.get("depends_on_ruling") or "None.") + ("\n\n" + section("Source note", a["note"]) if a.get("note") else ""),
             acceptance=a["check"],
             metadata={"source_id": a["id"], "use_case": a["use_case"], "eval_level": a["eval_level"], "failure_witness": a["failure_witness"], "test": test_by_ac[a["id"]]})
        edge(key, "test-" + test_by_ac[a["id"]].lower().replace("-", ""), "blocks")
        edge(key, uc_keys[a["use_case"]], "relates_to")
        for rid in parse_ids(a.get("depends_on_ruling", "")):
            if rid in ruling_keys:
                edge(key, ruling_keys[rid], "blocks")

    test_keys = {}
    for t in tests:
        key = "test-" + t["id"].lower().replace("-", "")
        test_keys[t["id"]] = key
        ac = acs[t["acceptance_criterion"]]
        primary_feature = ucs[ac["use_case"]]["feature"]
        node(key, t["id"], f"{t['id']} — {t['type']} for {t['acceptance_criterion']}", "task", parent=feature_keys[primary_feature],
             priority=1 if t["eval_level"] == "L2" else 2,
             labels=["test", "eval", t["eval_level"].lower(), "verification"],
             description=section("Procedure", t["procedure"]) + "\n\n" + section("Pass condition", t["pass_condition"]) + "\n\n" + section("Fail condition", t["fail_condition"]) + "\n\n" + section("Evidence artifact", t["evidence_artifact"]) + ("\n\n" + section("Non-vacuity / source note", acs[t["acceptance_criterion"]]["note"]) if acs[t["acceptance_criterion"]].get("note") else ""),
             acceptance=f"Produce the named evidence artifact. The test passes only if the pass condition holds and the fail condition is demonstrably detectable where the eval level requires a mutation, negative fixture, or drill.",
             metadata={"source_id": t["id"], "acceptance_criterion": t["acceptance_criterion"], "test_type": t["type"], "eval_level": t["eval_level"]})
        edge(key, uc_keys[ac["use_case"]], "blocks")

    fn_keys = {}
    for t in matrix["tasks_next_stage"] + matrix["modules_stage_after_next"]:
        key = "task-" + t["id"].lower().replace("-", "")
        fn_keys[t["id"]] = key
        node(key, t["id"], f"{t['id']} — {t['title']}", "task", parent=stage_keys[t["stage"]],
             priority=1 if t["stage"] == "S0" else 2,
             labels=["function", "task", t["stage"].lower(), "implementation"],
             description=section("Task", t["title"]) + "\n\n" + section("Linked acceptance criteria", ", ".join(t.get("links", []))),
             acceptance="The linked acceptance criteria pass with their named tests and evidence artifacts.",
             metadata={"source_id": t["id"], "stage": t["stage"], "acceptance_criteria": t.get("links", [])})

    # Explicit S0/S1 function dependencies.
    if "FN-02" in fn_keys and "FN-01" in fn_keys:
        edge(fn_keys["FN-02"], fn_keys["FN-01"])
    if "FN-03" in fn_keys and "FN-01" in fn_keys:
        edge(fn_keys["FN-03"], fn_keys["FN-01"])
    if "FN-04" in fn_keys:
        for dep in ("FN-02", "FN-03"):
            if dep in fn_keys:
                edge(fn_keys["FN-04"], fn_keys[dep])
    if "FN-06" in fn_keys:
        for rid in ("R-01", "R-02"):
            edge(fn_keys["FN-06"], ruling_keys[rid])
    if "FN-07" in fn_keys:
        edge(fn_keys["FN-07"], "gate-g01")

    pr_keys = {}
    for p in matrix["pr_slices"]:
        key = "pr-" + p["id"].lower().replace("-", "")
        pr_keys[p["id"]] = key
        node(key, p["id"], p["title"], "task", parent=stage_keys[p["stage"]],
             priority=1 if p["stage"] == "S0" else 2 if p["stage"] != "S5" else 3,
             status="deferred" if p["stage"] == "S5" else "open",
             labels=["delivery", "pr-slice", p["stage"].lower()],
             description=section("Delivery slice", p["title"]) + "\n\n" + section("Branch", p["branch"]) + "\n\n" + section("Covers", ", ".join(p["covers"])),
             acceptance="The covered features and tasks are implemented, their AC tests produce evidence, review findings are dispositioned, and the stage gate records the result. Opening, pushing, and merging remain separate approvals.",
             metadata={"source_id": p["id"], "stage": p["stage"], "branch": p["branch"], "covers": p["covers"]})
        for covered in p["covers"]:
            if covered in fn_keys:
                edge(key, fn_keys[covered])
            elif covered in feature_keys:
                edge(key, feature_keys[covered])

    gate_keys = {}
    gate_blockers = {
        "G-01": ["AC-01", "AC-02", "AC-03", "PR-01", "PR-02"],
        "G-02": ["AC-04", "AC-05", "AC-06", "AC-07", "AC-18", "AC-19", "PR-03", "PR-04"],
        "G-03": ["AC-08", "AC-09", "AC-10", "AC-16", "PR-05", "PR-06"],
        "G-04": ["AC-11", "AC-12", "AC-13", "PR-07", "PR-08"],
        "G-05": ["AC-14", "AC-15", "PR-09"],
        "G-06": ["R-04", "R-07"],
    }
    for g in matrix["gates"]:
        key = "gate-" + g["id"].lower().replace("-", "")
        gate_keys[g["id"]] = key
        node(key, g["id"], f"{g['id']} — {g['name']}", "milestone", parent=stage_keys[g["stage"]],
             priority=1 if g["id"] == "G-01" else 2,
             status="deferred" if g["id"] == "G-06" else "open",
             labels=["gate", "owner-ruling", g["stage"].lower()],
             description=section("Gate", g["name"]) + "\n\n" + section("Eval floor", g["eval_floor"]) + "\n\n" + section("Evidence required", "\n".join(f"- {e}" for e in g["evidence_required"])) + "\n\n" + section("Ruling owner", "Project owner"),
             acceptance="Every named evidence artifact exists, is cited in the gate record, and the project owner records the gate decision. Narrative progress does not pass this gate.",
             metadata={"source_id": g["id"], "stage": g["stage"], "eval_floor": g["eval_floor"], "evidence_required": g["evidence_required"]})
        for blocker in gate_blockers[g["id"]]:
            if blocker in ac_keys:
                edge(key, ac_keys[blocker])
            elif blocker in pr_keys:
                edge(key, pr_keys[blocker])
            elif blocker in ruling_keys:
                edge(key, ruling_keys[blocker])

    # Stage and feature sequencing.
    sequence = [("S1", "G-01"), ("S2", "G-02"), ("S3", "G-03"), ("S4", "G-04"), ("S5", "G-05")]
    for stage_id, gate_id in sequence:
        edge(stage_keys[stage_id], gate_keys[gate_id])
    feature_gate_blockers = {
        "S1": "G-01", "S2": "G-02", "S3": "G-03", "S4": "G-04", "S5": "G-06",
    }
    for f in enriched_features:
        gate_id = feature_gate_blockers.get(f["stage"])
        if gate_id:
            edge(feature_keys[f["id"]], gate_keys[gate_id])
        conditional = {("F-03", "R-10"), ("F-11", "R-11")}
        for rid in parse_ids(f.get("depends_on_ruling", "")):
            if rid in ruling_keys and not (f["id"] == "F-04" and rid == "R-06"):
                if (f["id"], rid) in conditional:
                    edge(feature_keys[f["id"]], ruling_keys[rid], "relates_to")
                else:
                    edge(feature_keys[f["id"]], ruling_keys[rid])

    graph = {"nodes": nodes, "edges": edges}
    GRAPH.write_text(json.dumps(graph, indent=1, ensure_ascii=False) + "\n")

    # ---- Human-readable backlog index ----
    lines = [
        "# Beads Backlog Index", "",
        "This index maps every roadmap ID to its beads ID. The live beads database is created from `beads-graph.json`; `.beads/issues.jsonl` is the exported interchange record.", "",
        f"Total beads: **{len(nodes)}**. Blocking edges: **{sum(1 for e in edges if e['type'] == 'blocks')}**. Traceability edges: **{sum(1 for e in edges if e['type'] == 'relates_to')}**.", "",
        "## Stages", "",
    ]
    for s in enriched_stages:
        lines.append(f"- `{s['id']}` → `{bead_id(s['id'])}` — {s['name']}")
    lines += ["", "## Traceability", "", "| Feature | Stage | Capabilities | Behaviours | Functions/tasks | Delivery | ACs | Tests | Gate | Outcome |", "|---|---|---|---|---|---|---|---|---|---|"]
    for t in traceability:
        lines.append("| " + " | ".join([
            f"`{t['feature']}` → `{bead_id(t['feature'])}`", t["stage"], ", ".join(t["capabilities"]),
            ", ".join(t["behaviours"]) or "Deferred", ", ".join(t["function_tasks"]) or "Feature bead",
            ", ".join(t["delivery_slices"]), ", ".join(t["acceptance_criteria"]) or "Deferred at G-06",
            ", ".join(t["tests"]) or "Deferred at G-06", t["gate"], t["outcome"],
        ]) + " |")
    lines += ["", "## Decisions and gates", ""]
    for r in matrix["rulings"]:
        lines.append(f"- `{r['id']}` → `{bead_id(r['id'])}` — {r['question']}")
    for g in matrix["gates"]:
        lines.append(f"- `{g['id']}` → `{bead_id(g['id'])}` — {g['name']} ({g['stage']})")
    lines += ["", "## Working the backlog", "", "```bash", "bd ready", "bd blocked", "bd show <bead-id>", "bd graph", "```", "", "Stage 0 is the only stage with a full function/task decomposition. Stage 1 has a module-level task. Later work is held at feature level until its stage becomes next, matching the roadmap's depth-grading rule.", "", "---", "", "Authored by Musebot-Astro.", ""]
    BACKLOG_MD.write_text("\n".join(lines))

    # ---- Roadmap markdown ----
    rl = [
        "# Ontology-Driven Observability — Refined Product Roadmap", "",
        f"Execution roadmap version **2.0**, built from traceability matrix **v1.3** without changing its IDs or decided values.", "",
        "## Product outcome", "", SCOPE["product_outcome"], "",
        "## Scope", "", "### In scope", "",
    ]
    rl += [f"- {x}" for x in SCOPE["in_scope"]]
    rl += ["", "### Out of scope", ""]
    rl += [f"- {x}" for x in SCOPE["out_of_scope"]]
    rl += ["", "## Success measures", ""]
    rl += [f"- {x}" for x in SCOPE["success_measures"]]
    rl += ["", "## Stage roadmap", ""]
    for s in enriched_stages:
        rl += [f"### {s['name']}", "", f"**Outcome:** {s['outcome']}", "", f"**Features:** {', '.join(s['features'])}", "", f"**Exit gate:** {s['gate']} — {gates[s['gate']]['name']} ({gates[s['gate']]['eval_floor']})", "", f"**Ruling dependency:** {s.get('depends_on_ruling') or 'None.'}", ""]
    rl += ["## Traceability contract", "", "Every feature traces to a capability, behaviour, outcome, delivery slice, and gate. Features outside Stage 5 also trace to acceptance criteria and a named test/eval. Stage 5 features intentionally stop at feature level until G-06; inventing their criteria now would be false precision.", "", "The machine-readable record is `data/execution-matrix-v2.0.json`. The beads graph is `backlog/beads-graph.json`, and the source-to-bead index is `backlog/BACKLOG.md`.", "", "## Decisions that control the critical path", ""]
    for rid in ["R-01", "R-02", "R-06", "R-09"]:
        r = rulings[rid]
        rl.append(f"- **{rid}:** {r['question']} Recommendation: {r['recommendation']}")
    rl += ["", "## Negative space", "", "The roadmap records 16 considered-and-killed options, including an off-the-shelf AutoRCA assumption, labelled-property-graph stores, literal ContextService reuse, deep NeuroStrata integration, and NeuroStrata as system of record. They remain in the execution matrix so the decisions are not reopened by accident.", "", "---", "", "Authored by Musebot-Astro.", ""]
    ROADMAP_MD.write_text("\n".join(rl))

    # ---- HTML rendering ----
    stage_cards = ""
    for s in enriched_stages:
        stage_cards += f"""<section class="stage"><div class="stage-head"><span>{s['id']}</span><h3>{html.escape(s['name'])}</h3></div><p>{html.escape(s['outcome'])}</p><p><strong>Features:</strong> {', '.join(s['features'])}</p><p><strong>Gate:</strong> {s['gate']} · {html.escape(gates[s['gate']]['eval_floor'])}</p></section>"""
    trace_rows = ""
    for t in traceability:
        trace_rows += "<tr>" + "".join(f"<td>{html.escape(str(x))}</td>" for x in [t["feature"], t["stage"], ", ".join(t["capabilities"]), ", ".join(t["behaviours"]) or "Deferred", ", ".join(t["acceptance_criteria"]) or "Deferred at G-06", ", ".join(t["tests"]) or "Deferred at G-06", ", ".join(t["delivery_slices"]), t["gate"], t["outcome"]]) + "</tr>"
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Ontology-Driven Observability — Refined Product Roadmap</title><style>body{{font-family:Inter,system-ui,sans-serif;margin:0;background:#f6f7fb;color:#172033}}main{{max-width:1180px;margin:auto;padding:40px 22px 64px}}header{{background:linear-gradient(135deg,#172554,#075985);color:white;border-radius:24px;padding:38px}}h1{{font-size:42px;line-height:1.05;margin:0 0 14px}}header p{{font-size:18px;max-width:820px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px;margin:22px 0}}.stage,.panel{{background:white;border:1px solid #dbe2ef;border-radius:18px;padding:22px;box-shadow:0 8px 28px rgba(23,32,51,.06)}}.stage-head span{{background:#e0f2fe;color:#075985;padding:5px 9px;border-radius:999px;font-weight:700}}table{{width:100%;border-collapse:collapse;background:white;font-size:13px}}th,td{{border-bottom:1px solid #e5e7eb;text-align:left;vertical-align:top;padding:9px}}th{{background:#eef2ff}} .wrap{{overflow:auto;border-radius:16px}}li{{margin:7px 0}}code{{background:#eef2ff;padding:2px 5px;border-radius:5px}}</style></head><body><main><header><p>REFINED PRODUCT ROADMAP · VERSION 2.0</p><h1>Ontology-Driven Observability</h1><p>{html.escape(SCOPE['product_outcome'])}</p><p><strong>{len(nodes)} beads</strong> · 14 capabilities · 22 features · 11 behaviours · 19 acceptance criteria · 19 tests/evals · 6 gates · 11 rulings</p></header><h2>Stage roadmap</h2><div class="grid">{stage_cards}</div><div class="panel"><h2>Scope discipline</h2><p>The pilot proves one operational loop at a time. It does not buy a platform, automate remediation, or scale the agent before the preceding gate produces evidence.</p><ul>{''.join(f'<li>{html.escape(x)}</li>' for x in SCOPE['out_of_scope'])}</ul></div><h2>Traceability</h2><div class="wrap"><table><thead><tr><th>Feature</th><th>Stage</th><th>Capabilities</th><th>Behaviours</th><th>ACs</th><th>Tests</th><th>Delivery</th><th>Gate</th><th>Outcome</th></tr></thead><tbody>{trace_rows}</tbody></table></div><div class="panel"><h2>Execution record</h2><p>The normative baseline is <code>data/traceability-matrix-v1.3.json</code>. The refined execution matrix is <code>data/execution-matrix-v2.0.json</code>. The beads graph is <code>backlog/beads-graph.json</code>.</p></div></main></body></html>"""
    ROADMAP_HTML.write_text(doc)
    print(f"Built execution matrix v2.0, {len(nodes)} beads, {len(edges)} edges")


if __name__ == "__main__":
    main()
