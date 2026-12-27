"""Synthesize frozen aggregate evidence without fitting or authorizing any model."""

import json
import math
from pathlib import Path

import pandas as pd

if __package__:
    from . import evidence
else:
    import evidence

CONFIG = Path("research/configs/e10_gates.json")
IDS = "e01 e02 e03 e03b e03c e03d e04 e05 e06 e07 e09".split()
STATUSES = {"REJECTED", "DIAGNOSTIC_ONLY", "CHALLENGER_PROMISING", "BLOCKED"}


def report(e):
    return Path("docs/methodology.md" if e == "e01" else f"docs/{e}_report.md")


def sources(cfg):
    """Require the archived snapshot, including separate pins for pre-manifest CSVs."""
    if set(cfg["manifest_sha256"]) != set(IDS):
        raise ValueError("Incomplete evidence inventory")
    paths = []
    tables = {}
    for e in IDS:
        folder = Path("reports") / e
        manifest = folder / "input.json"
        if evidence.digest(manifest) != cfg["manifest_sha256"][e]:
            raise ValueError(f"Changed manifest for {e}")
        paths.extend([manifest, report(e)])
        metadata = json.loads(manifest.read_text())
        hashes = metadata.get("output_sha256", {})
        if e in ("e01", "e02"):
            hashes = {
                Path(k).name: v
                for k, v in cfg["legacy_csv_sha256"].items()
                if Path(k).parent == folder
            }
        if not hashes:
            raise ValueError(f"No evidence hashes for {e}")
        for name, expected in hashes.items():
            path = folder / name
            if evidence.digest(path) != expected:
                raise ValueError(f"Changed output {path}")
            paths.append(path)
            if path.suffix == ".csv":
                tables[f"{e}/{path.stem}"] = pd.read_csv(path, float_precision="round_trip")
    return tables, paths


def matrix(tables):
    """Numeric contrasts come from CSVs. Interpretations apply only to the pinned snapshot."""
    rows = []

    def add(
        e,
        file,
        sample,
        metric,
        key,
        left,
        right,
        status,
        conclusion,
        limit,
        where=None,
        interval=None,
    ):
        source = e + "/" + file
        data = tables[source]
        if where:
            for field, value in where.items():
                data = data[data[field].isin(value if isinstance(value, list) else [value])]

        def unique(k, col):
            return (data[data[key] == k] if key else data)[col].drop_duplicates().item()

        doc = report(e).read_text()
        question = (
            doc.split("## 1. Research question")[-1]
            if e != "e01"
            else doc.split("## Question, literature and hypothesis")[-1]
        )
        row = dict(
            experiment_id=e.upper(),
            research_question=question.strip().split("?")[0] + "?",
            sample_horizon=sample,
            metric=metric,
            baseline=left[0],
            baseline_value=unique(*left),
            challenger=right[0],
            challenger_value=unique(*right),
            change=unique(*right) - unique(*left),
            ci95_low=None,
            ci95_high=None,
            statistical_conclusion=conclusion,
            critical_limitation=limit,
            governance_status=status,
            evidence_csv="reports/" + source + ".csv",
            report=str(report(e)),
        )
        if interval:
            row.update(
                ci95_low=unique(right[0], interval[0]), ci95_high=unique(right[0], interval[1])
            )
        rows.append(row)

    add(
        "e01",
        "results",
        "3384069 OOT snapshots / 12m",
        "Brier",
        None,
        ("raw", "raw_brier"),
        ("recalibrated", "calibrated_brier"),
        "REJECTED",
        "Update increased paired loss.",
        "Adjacent label windows overlap.",
        {"period": "All"},
        ("lower95", "upper95"),
    )
    add(
        "e02",
        "results_overall",
        "3384069 snapshots / 13 origins / 12m",
        "Brier",
        "strategy",
        ("frozen_raw", "brier"),
        ("rolling_intercept_12m", "brier"),
        "REJECTED",
        "Primary update increased paired loss despite better mean agreement.",
        "Previously inspected OOT and frozen upstream fit.",
        interval=("brier_lower95", "brier_upper95"),
    )
    add(
        "e03",
        "resolution_selection_diagnostics",
        "7552 vs 2426 resolved OOT / 36m follow-up",
        "LGD bias",
        "group",
        ("OOT", "bias"),
        ("at_least_36m", "bias"),
        "BLOCKED",
        "Longer follow-up reduced bias while MAE rose.",
        "No 60-month OOT support. Selection changes with vintage.",
        where={"dimension": ["split", "followup"]},
        interval=("bias_change_lo", "bias_change_hi"),
    )
    add(
        "e03b",
        "target_sensitivity_comparison",
        "3856 matched chains / 12m linkage",
        "mean LGD",
        "target",
        ("archived", "realized"),
        ("consolidated", "realized"),
        "DIAGNOSTIC_ONLY",
        "Consolidation lowered recorded LGD.",
        "Terminal ownership and intermediate costs are unverified.",
        {"scope": "matched_chains"},
        ("mean_lo", "mean_hi"),
    )
    add(
        "e03c",
        "probation_sensitivity_summary",
        "4427 common OOT entries / 2 vs 3m probation",
        "mean LGD",
        "rule",
        ("archived_bug_2m", "common_realized"),
        ("strict_3m", "common_realized"),
        "DIAGNOSTIC_ONLY",
        "Strict counting raised matched LGD.",
        "Resolved intersection excludes slow workouts.",
        {"scope": "OOT"},
        ("change_lo", "change_hi"),
    )
    add(
        "e03d",
        "matched_sample_comparison",
        "6464 matched OOT entries / 3m probation",
        "mean LGD",
        "rule",
        ("duplicated_baseline", "realized"),
        ("first_episode_consolidated", "realized"),
        "DIAGNOSTIC_ONLY",
        "Consolidation raised matched LGD but lowered full-sample LGD.",
        "Unique assignment cannot establish economic ownership.",
        interval=("realized_lo", "realized_hi"),
    )
    add(
        "e04",
        "model_comparison",
        "101435 OOT snapshots / 12m",
        "Brier",
        "model",
        ("logistic", "brier"),
        ("spline_logistic", "brier"),
        "CHALLENGER_PROMISING",
        "Spline lowered both paired losses but still overpredicted.",
        "Single retrospective fit and loan sample.",
        interval=("brier_lo", "brier_hi"),
    )
    add(
        "e05",
        "lifetime_pd_comparison",
        "8015 entrants / 36m",
        "Brier",
        "model",
        ("naive_12m", "brier"),
        ("competing", "brier"),
        "BLOCKED",
        "Lower descriptive Brier with material cohort underprediction.",
        "Two entry cohorts and limited tail support.",
        {"cohort": "pooled", "month": 36},
    )
    add(
        "e06",
        "macro_rolling_eval",
        "25 origins / 12m",
        "RMSE",
        "model",
        ("historical_mean", "rmse"),
        ("satellite", "rmse"),
        "REJECTED",
        "Neither macro method beat mean RMSE. Vasicek extrapolated severely.",
        "Revised macro history with assumed releases.",
    )
    add(
        "e07",
        "ead_segment_horizon_eval",
        "134389 EAD rows / 0-60m and 682597 staging snapshots",
        "EAD MAE USD",
        "method",
        ("current_balance", "mae"),
        ("contractual_amortization", "mae"),
        "CHALLENGER_PROMISING",
        "Contractual won 15 of 25 MAE cells. SICR response was flat near 2x.",
        "Default-conditioned exposure and sparse monthly staging.",
        {"ltv": "all", "horizon": "all"},
    )
    add(
        "e09",
        "perturbation_robustness",
        "101435 OOT snapshots / 12m and 10 narrative cases",
        "spline AUROC",
        "scenario",
        ("clean", "auroc"),
        ("missing_0.3", "auroc"),
        "BLOCKED",
        "Masking impaired ranking. Existing generator returned all invalid claims.",
        "Synthetic cases and no analyst outcome study.",
        {"model": "spline_logistic"},
    )
    return pd.DataFrame(rows)


def observations(t):
    """Gate ID to observed statistic, aggregate source and evidence class."""
    measured = {}

    def record(key, stat, source, kind="measured"):
        measured[key] = (float(stat), "reports/" + source + ".csv", kind)

    file = "e04/model_comparison"
    spline = t[file].set_index("model").loc["spline_logistic"]
    record("PD01", spline.brier_hi, file)
    record("PD02", spline.oe, file)
    record("PD03", spline.calibration_slope, file)
    file = "e09/perturbation_robustness"
    stress = t[file].query("model=='spline_logistic'").set_index("scenario")
    record("PD04", stress.at["clean", "auroc"] - stress.at["missing_0.3", "auroc"], file)
    file = "e05/lifetime_pd_comparison"
    check = t[file].query("month in [12,24,36]")
    record(
        "LT01", (check.query("cohort!='pooled' and model=='competing'").oe - 1).abs().max(), file
    )
    pooled = check.query("cohort=='pooled'").pivot(index="month", columns="model", values="brier")
    record("LT03", (pooled.competing < pooled.naive_12m).sum(), file)
    file = "e05/competing_risks_summary"
    last = t[file].query("month==36")
    record("LT02", (last.predicted_prepay - last.observed_prepay).abs().max(), file)
    file = "e03/resolution_selection_diagnostics"
    record("LG01", t[file].query("dimension=='split' and group=='OOT'").oe.item(), file)
    file = "e03d/cash_flow_uniqueness_audit"
    counts = t[file].set_index("rule").repeated_terminal_assignments
    record("LG02", counts["duplicated_baseline"], file)
    record("LG04", counts.drop("duplicated_baseline").max(), file)
    file = "e03b/post_cure_reconciliation"
    record(
        "LG03", t[file].query("dimension=='cures' and group=='fallback'").mod_signal.item(), file
    )
    file = "e07/ead_segment_horizon_eval"
    total = t[file].query("horizon=='all' and ltv=='all'").set_index("method")
    for gate, col in [("EA01", "mae"), ("EA02", "rmse")]:
        record(
            gate, total.at["contractual_amortization", col] / total.at["current_balance", col], file
        )
    cells = (
        t[file]
        .query("horizon!='all' and ltv!='all'")
        .pivot(index=["horizon", "ltv"], columns="method", values="mae")
    )
    record("EA03", (cells.contractual_amortization <= cells.current_balance).sum(), file)
    file = "e07/sicr_threshold_sensitivity"
    q = t[file].query("rule=='base_2x' and period!='pooled'")
    record("SI01", (q.flip_rate > 0).sum(), file)
    record(
        "SI02",
        t[file]
        .query("period=='pooled' and rule in ['relative_1.9x','relative_2.1x']")
        .flip_rate.max(),
        file,
    )
    record("SI03", q.period.nunique(), file, "coverage")
    file = "e06/macro_rolling_eval"
    rmse = t[file].groupby("model").rmse.first()
    record("MA01", rmse.vasicek / rmse.historical_mean, file)
    record("MA03", rmse.satellite / rmse.historical_mean, file)
    vintages = t[file].get("vintage_id")
    record(
        "MA05",
        0 if vintages is None else t[file].origin[vintages.notna()].nunique(),
        file,
        "coverage",
    )
    file = "e06/scenario_sensitivity"
    ordered = t[file].groupby("model").ordered.sum()
    record("MA02", ordered.vasicek, file)
    record("MA04", ordered.satellite, file)
    file = "e09/narrative_guardrail_audit"
    valid = t[file].valid
    record("AI01", t[file].existing_flagged[~valid].sum(), file)
    record("AI02", t[file].existing_returned[~valid].sum(), file)
    record("AI03", (valid & t[file].existing_returned & ~t[file].existing_flagged).sum(), file)
    return measured


def passes(value, op, target):
    if not math.isfinite(value):
        raise ValueError("Nonfinite measurement")
    if op == "between":
        return target[0] <= value <= target[1]
    return {"le": value <= target, "eq": value == target, "lt": value < target}[op]


def gates(cfg, tables):
    metrics = observations(tables)
    rows = []
    for component, rules in cfg["components"].items():
        for key, measure, op, target in rules:
            value, source, kind = metrics.pop(key)
            rows.append(
                dict(
                    component=component,
                    gate_id=key,
                    measure=measure,
                    operator=op,
                    threshold=json.dumps(target),
                    observed=value,
                    evidence_type=kind,
                    status="PASS" if passes(value, op, target) else "FAIL",
                    evidence_csv=source,
                )
            )
    if metrics:
        raise ValueError("Unmapped gate evidence")
    frame = pd.DataFrame(rows)
    frame["component_status"] = frame.groupby("component").status.transform(
        lambda s: "PASS" if s.eq("PASS").all() else "FAIL"
    )
    return frame


def study(cfg):
    tables, paths = sources(cfg)
    experiments = matrix(tables)
    decisions = gates(cfg, tables)
    output = {"experiment_synthesis_matrix": experiments, "validation_gates": decisions}
    statuses = decisions.set_index("component").component_status.to_dict()
    extra = dict(
        component_status=statuses,
        e08="REVIEW_REQUIRED" if decisions.status.eq("PASS").all() else "BLOCKED",
        experiments=len(experiments),
    )
    return output, paths, extra


def run(config=CONFIG, output=Path("reports/e10")):
    cfg = json.loads(config.read_text())
    tables, paths, extra = study(cfg)
    output.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for name, table in tables.items():
        path = output / (name + ".csv")
        table.to_csv(path, index=False, float_format="%.12g")
        hashes[path.name] = evidence.digest(path)
    manifest = dict(
        **extra,
        config=cfg,
        config_sha256=evidence.digest(config),
        code_sha256=evidence.digest(__file__),
        pandas=pd.__version__,
        input_sha256={
            str(p): evidence.digest(p)
            for p in [*paths, "poetry.lock", "research/experiments/evidence.py"]
        },
        output_sha256=hashes,
    )
    (output / "input.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    run()
