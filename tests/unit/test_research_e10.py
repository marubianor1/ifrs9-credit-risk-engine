import csv
import hashlib
import json
import operator
from pathlib import Path

import pytest
from research.experiments import e10

ROOT = Path("reports/e10")


def read(name):
    with (ROOT / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def test_source_inventory_and_contrasts():
    cfg = json.loads(e10.CONFIG.read_text())
    _, paths = e10.sources(cfg)
    rows = read("experiment_synthesis_matrix.csv")
    assert [r["experiment_id"].lower() for r in rows] == e10.IDS
    for row in rows:
        exp = row["experiment_id"].lower()
        assert Path("reports", exp, "input.json") in paths
        assert Path(row["report"]).is_file()
        assert Path(row["evidence_csv"]) in paths
        assert row["governance_status"] in e10.STATUSES
        assert float(row["change"]) == pytest.approx(
            float(row["challenger_value"]) - float(row["baseline_value"]), abs=1e-10
        )
        if row["ci95_low"]:
            assert float(row["ci95_low"]) <= float(row["change"]) <= float(row["ci95_high"])
    assert float(rows[2]["challenger_value"]) == pytest.approx(0.130236239069)


def test_gate_decisions_and_rollup():
    cfg = json.loads(e10.CONFIG.read_text())
    manifest = json.loads((ROOT / "input.json").read_text())
    rows = read("validation_gates.csv")
    rules = {
        key: (component, measure, op, target)
        for component, group in cfg["components"].items()
        for key, measure, op, target in group
    }
    assert len(rows) == len(rules) == 25
    assert len(cfg["components"]) == 7
    decisions = {name: "PASS" for name in cfg["components"]}
    for row in rows:
        name, measure, op, target = rules.pop(row["gate_id"])
        assert (name, measure, op, target) == (
            row["component"],
            row["measure"],
            row["operator"],
            json.loads(row["threshold"]),
        )
        assert row["evidence_csv"] in manifest["input_sha256"]
        x = float(row["observed"])
        ok = (
            target[0] <= x <= target[1]
            if op == "between"
            else {"lt": operator.lt, "le": operator.le, "eq": operator.eq}[op](x, target)
        )
        assert row["status"] == ("PASS" if ok else "FAIL")
        if not ok:
            decisions[name] = "FAIL"
    assert manifest["component_status"] == decisions
    assert all(row["component_status"] == decisions[row["component"]] for row in rows)
    assert manifest["e08"] == ("BLOCKED" if "FAIL" in decisions.values() else "REVIEW_REQUIRED")


def test_manifest_and_replay(tmp_path):
    e10.run(output=tmp_path)
    manifest = json.loads((ROOT / "input.json").read_text())
    for name, digest in manifest["output_sha256"].items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest
        assert (ROOT / name).read_bytes() == (tmp_path / name).read_bytes()
    for source, digest in manifest["input_sha256"].items():
        assert hashlib.sha256(Path(source).read_bytes()).hexdigest() == digest


def test_thresholds_and_evidence_drift():
    assert e10.passes(0.9, "between", [0.9, 1.1])
    assert not e10.passes(0, "lt", 0)
    with pytest.raises(ValueError):
        e10.passes(float("nan"), "le", 1)
    cfg = json.loads(e10.CONFIG.read_text())
    cfg["manifest_sha256"]["e01"] = "0" * 64
    with pytest.raises(ValueError, match="Changed manifest"):
        e10.sources(cfg)
