"""Read-only portfolio smoke tests on public aggregate data."""

import ast
from pathlib import Path

import pandas as pd
import pytest
import streamlit as st
from app.services import research
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[2] / "app"
VIEWS = sorted((APP / "research").glob("research_*.py"))


def test_aggregate_artifacts_and_cache_isolation():
    key = "e10/validation_gates"
    gates = research.load(key)
    assert len(gates) == 25 and gates.status.eq("PASS").sum() == 10
    gates.loc[:, "status"] = "changed"
    assert research.load(key).status.eq("PASS").sum() == 10
    assert research.load("e11/input")["config"]["version"] == 1
    assert research.load("e16").startswith("<svg")
    assert research.load("literature").reference_id.nunique() == 42
    for key in ["../../data/silver", "e08/input", "e01/../../.env", "artifacts/pd"]:
        assert research.load(key) is None


def test_missing_artifacts_and_invalid_formats(monkeypatch, tmp_path):
    monkeypatch.setattr(research, "ROOT", tmp_path)
    for key in ("e11/input", "e01/results", "e04", "wp1"):
        assert research.load(key) is None
        path = tmp_path / research.FILES[key]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")
        assert research.load(key) is None
    assert not research.available("wp2")


def test_research_dependencies_are_presentation_only():
    allowed = {
        "__future__",
        "json",
        "pathlib",
        "pandas",
        "streamlit",
        "app.components.metrics",
        "app.services.research",
        "app.research.views",
    }
    for path in [APP / "services/research.py", *(APP / "research").glob("*.py")]:
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                assert all(alias.name in allowed for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                assert node.module in allowed
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                assert node.func.attr not in {
                    "fit",
                    "fit_predict",
                    "predict",
                    "simulate",
                    "read_parquet",
                    "read_sql",
                    "train",
                }


@pytest.mark.parametrize("page", VIEWS, ids=lambda p: p.stem)
def test_pages_without_any_artifacts(page, monkeypatch, tmp_path):
    monkeypatch.setattr(research, "ROOT", tmp_path)
    app = AppTest.from_file(str(page)).run(timeout=20)
    assert not app.exception and app.info


def test_controls_use_only_precomputed_rows(monkeypatch):
    # Core page import tests may have cached this helper under a fake Streamlit.
    from app.components import metrics

    monkeypatch.setattr(metrics, "st", st)

    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected individual-level data access")

    monkeypatch.setattr(pd, "read_parquet", forbidden)
    wp2 = AppTest.from_file(str(APP / "research/research_wp2.py")).run()
    assert not wp2.exception
    assert wp2.dataframe[0].value.iloc[0]["Model"] == "survival"
    wp2.toggle[0].set_value(True).run()
    assert wp2.dataframe[0].value.iloc[0]["Model"] == "two_part"
    axis = AppTest.from_file(str(APP / "research/research_axis4.py")).run()
    assert len(axis.dataframe[0].value) == 5
    axis.selectbox[0].select("cost_0").run()
    assert not axis.exception
    assert axis.metric[1].value == "0.00"
    selected = axis.dataframe[0].value
    assert (selected["Decision cost"] == selected["Weighted error"]).all()
