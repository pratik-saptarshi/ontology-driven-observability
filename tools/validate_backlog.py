#!/usr/bin/env python3
"""Validate the refined roadmap and beads graph.

This checks structure and traceability. It does not claim that a gate has
passed; gates pass only on the named evidence artifacts in the roadmap.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
errors = []
warnings = []

def require(condition, message):
    if not condition:
        errors.append(message)

base = json.loads((ROOT / "data/traceability-matrix-v1.3.json").read_text())
execm = json.loads((ROOT / "data/execution-matrix-v2.0.json").read_text())
graph = json.loads((ROOT / "backlog/beads-graph.json").read_text())

require(execm["baseline_matrix_version"] == "1.3", "Execution matrix baseline is not v1.3")
require(execm["execution_matrix_version"] == "2.0", "Execution matrix version is not 2.0")
require(len(execm["capabilities"]) == 14, "Expected 14 capabilities")
require(len(execm["features"]) == 22, "Expected 22 features")
require(len(execm["behaviours"]) == 11, "Expected 11 behaviours")
require(len(execm["acceptance_criteria"]) == 19, "Expected 19 acceptance criteria")
require(len(execm["tests"]) == 19, "Expected 19 tests")
require(len(execm["gates"]) == 6, "Expected 6 gates")
require(len(execm["rulings"]) == 11, "Expected 11 rulings")
require(len(execm["traceability"]) == 22, "Expected 22 traceability rows")

cap_ids = {c["id"] for c in execm["capabilities"]}
feature_ids = {f["id"] for f in execm["features"]}
behaviour_ids = {b["id"] for b in execm["behaviours"]}
ac_ids = {a["id"] for a in execm["acceptance_criteria"]}
test_ids = {t["id"] for t in execm["tests"]}
gate_ids = {g["id"] for g in execm["gates"]}

for row in execm["traceability"]:
    fid = row["feature"]
    require(set(row["capabilities"]) <= cap_ids, f"{fid} references an unknown capability")
    require(set(row["behaviours"]) <= behaviour_ids, f"{fid} references an unknown behaviour")
    require(set(row["acceptance_criteria"]) <= ac_ids, f"{fid} references an unknown AC")
    require(set(row["tests"]) <= test_ids, f"{fid} references an unknown test")
    require(row["gate"] in gate_ids, f"{fid} references an unknown gate")
    require(bool(row["outcome"]), f"{fid} has no outcome")
    if row["stage"] != "S5":
        require(bool(row["behaviours"]), f"{fid} has no behaviour")
        require(bool(row["acceptance_criteria"]), f"{fid} has no AC")
        require(bool(row["tests"]), f"{fid} has no test")
    else:
        require(not row["acceptance_criteria"], f"{fid} unexpectedly has pre-authored ACs")
        require(not row["tests"], f"{fid} unexpectedly has pre-authored tests")

# C-12 is UNVERIFIED and must not seed a feature.
require(all("C-12" not in f["links"] for f in execm["features"]), "C-12 seeds a feature")

for ac in execm["acceptance_criteria"]:
    require(bool(ac["check"]), f"{ac['id']} has no check")
    require(bool(ac["failure_witness"]), f"{ac['id']} has no failure witness")
    require(ac["eval_level"] in {"L0", "L1", "L2", "L3"}, f"{ac['id']} has an invalid eval level")

for test in execm["tests"]:
    require(test["acceptance_criterion"] in ac_ids, f"{test['id']} references an unknown AC")
    require(bool(test["procedure"]), f"{test['id']} has no procedure")
    require(bool(test["fail_condition"]), f"{test['id']} has no fail condition")
    require(bool(test["evidence_artifact"]), f"{test['id']} has no evidence artifact")

nodes = graph["nodes"]
edges = graph["edges"]
node_ids = [n["id"] for n in nodes]
node_keys = [n["key"] for n in nodes]
require(len(node_ids) == len(set(node_ids)), "Duplicate bead IDs")
require(len(node_keys) == len(set(node_keys)), "Duplicate bead keys")
require(len(nodes) == 126, f"Expected 126 beads, found {len(nodes)}")
key_set = set(node_keys)
for n in nodes:
    if "parent_key" in n:
        require(n["parent_key"] in key_set, f"{n['key']} has an unknown parent")
    require(bool(n["title"]), f"{n['key']} has no title")
    require(bool(n["description"]), f"{n['key']} has no description")
    require(bool(n["acceptance_criteria"]), f"{n['key']} has no acceptance criteria")
for e in edges:
    require(e["from_key"] in key_set, f"Edge starts at unknown key {e['from_key']}")
    require(e["to_key"] in key_set, f"Edge ends at unknown key {e['to_key']}")
    require(e["type"] in {"blocks", "relates_to"}, f"Unexpected edge type {e['type']}")

# Hygiene: no local paths and no standalone owner name in publishable data/docs.
banned = [r"/home/hatch", r"(?<![A-Za-z])Neo(?!4j)"]
for path in [
    ROOT / "data/execution-matrix-v2.0.json",
    ROOT / "backlog/beads-graph.json",
    ROOT / "backlog/BACKLOG.md",
    ROOT / "ROADMAP.md",
    ROOT / "docs/product-roadmap.html",
]:
    text = path.read_text()
    for pattern in banned:
        require(not re.search(pattern, text), f"Banned token {pattern!r} found in {path.relative_to(ROOT)}")

if warnings:
    print("Warnings:")
    for w in warnings:
        print(f"- {w}")
if errors:
    print("Validation failed:")
    for e in errors:
        print(f"- {e}")
    sys.exit(1)
print(f"Validation passed: {len(nodes)} beads, {len(edges)} edges, 22/22 features traced")
