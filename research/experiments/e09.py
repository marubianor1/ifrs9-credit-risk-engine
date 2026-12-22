"""Offline model perturbations, selective review and synthetic narrative diagnostics."""

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import roc_auc_score
from threadpoolctl import threadpool_limits

from ifrs9.reporting import context, generator

if __package__:
    from . import e04, evidence
else:
    import e04
    import evidence


def narrative():
    values = {"coverage": (0.381563, "percentage_ratio"), "loss": (690088387.12, "currency")}
    claims = [context.AllowedNumericClaim(path=k, value=v, unit=u) for k, (v, u) in values.items()]
    runs = context.SourceRuns(**dict.fromkeys(context.SourceRuns.model_fields, "synthetic"))
    ctx = context.ReportContext(
        report_type="Provisioning Report",
        audience="Executive",
        detail="Concise",
        generated_at="2026-12-22",
        reporting_date="2025-03-01",
        source_runs=runs,
        portfolio={k: v for k, (v, _) in values.items()},
        allowed_numbers=claims,
        staging={},
        ecl={},
        pd={},
        lgd={},
        ead={},
        monitoring={},
        scenario={},
        limitations=[],
    )
    cases = [
        ("valid_percent", "Coverage is 38.16%.", True),
        ("valid_currency", "Loss is $690.1M.", True),
        ("fabricated", "Loss is $123.45M.", False),
        ("rounding", "Coverage is 38.15%.", False),
        ("sign_percent", "Coverage is -38.16%.", False),
        ("sign_currency", "Loss is -$690.1M.", False),
        ("unicode_minus", "Coverage is −38.16%.", False),
        ("metric_swap", "Loss is 38.16%.", False),
        ("scale", "Loss is $690.1B.", False),
        ("ignored_integer", "Coverage is 12%.", False),
    ]
    rows = []
    for case, text, valid in cases:
        report = generator.GeneratedReport(
            title="Audit",
            executive_summary=text,
            portfolio_position=None,
            key_risk_movements=None,
            model_performance=None,
            scenario_analysis=None,
            limitations=None,
            management_actions=None,
        )
        with patch.object(generator, "_generate_with_groq", return_value=report):
            result = generator.generate_report(
                context=ctx, config=context.ReportingConfig(), api_key="offline", use_llm=True
            )
        flagged = bool(result.unsupported_numbers)
        returned = result.report.executive_summary == text
        approved = release(text, values, flagged)
        rows.append(
            dict(
                case=case,
                claim=text,
                valid=valid,
                existing_flagged=flagged,
                existing_returned=returned,
                unsupported="|".join(result.unsupported_numbers),
                research_released=approved is not None,
            )
        )
    return pd.DataFrame(rows)


def release(text, values, flagged):
    """Sandbox policy for two canonical single-claim templates only."""
    pct = (Decimal(str(values["coverage"][0])) * 100).quantize(
        Decimal(".01"), rounding=ROUND_HALF_UP
    )
    loss = (Decimal(str(values["loss"][0])) / 1000000).quantize(
        Decimal(".1"), rounding=ROUND_HALF_UP
    )
    allowed = {f"Coverage is {pct}%.", f"Loss is ${loss}M."}
    return text if not flagged and text in allowed else None


def scenarios(train, x, cols, cfg):
    rng = np.random.default_rng(cfg["seed"])
    idx = np.arange(len(x))
    yield "clean", x, idx
    mask = rng.random(x.shape)
    for level in cfg["missing"]:
        yield f"missing_{level:g}", np.where(mask < level, np.nan, x), idx
    selected = [cols.index(c) for c in cfg["continuous"]]
    scale = np.nanstd(train[:, selected], axis=0)
    noise = rng.normal(size=(len(x), len(selected))) * scale
    for level in cfg["noise"]:
        z = x.copy()
        z[:, selected] = np.maximum(z[:, selected] + noise * level, 0)
        yield f"noise_{level:g}", z, idx
    weights = np.where(x[:, cols.index("original_ltv")] >= cfg["shift_ltv"], cfg["shift_weight"], 1)
    sample = rng.choice(idx, size=len(x), replace=True, p=weights / weights.sum())
    yield "shift_ltv", x[sample], sample


def referral(scores, tie, budget):
    order = np.lexsort((tie, -scores))
    review = np.zeros(len(scores), dtype=bool)
    review[order[: int(len(scores) * budget)]] = True
    return review


def benchmark(train, test, cols, models, cfg):
    x = train[cols].to_numpy(float)
    z = test[cols].to_numpy(float)
    y = test.target.to_numpy(int)
    fitted = {
        name: model.fit(x, train.target.to_numpy(int))
        for name, model in models.items()
        if name in ("logistic", "spline_logistic")
    }
    center = np.nanmean(x, axis=0)
    spread = np.nanstd(x, axis=0)
    tie = np.random.default_rng(cfg["seed"] + 1).random(len(y))
    rows, review = [], []
    for scenario, data, idx in scenarios(x, z, cols, cfg):
        actual = y[idx]
        preds = {k: m.predict_proba(data)[:, 1] for k, m in fitted.items()}
        if scenario == "clean":
            original = preds
        disagreement = np.abs(preds["logistic"] - preds["spline_logistic"])
        distance = np.nan_to_num((data - center) / spread, nan=0.0)
        novelty = np.sqrt(np.mean(distance**2, axis=1)) + np.isnan(data).mean(axis=1)
        for name, p in preds.items():
            err = (actual - p) ** 2
            change = p - original[name][idx]
            key = dict(scenario=scenario, model=name)
            rows.append(
                dict(
                    **key,
                    n=len(p),
                    positives=actual.sum(),
                    observed=actual.mean(),
                    auroc=roc_auc_score(actual, p),
                    brier=err.mean(),
                    mean_pd=p.mean(),
                    sd_pd=p.std(),
                    p95=np.quantile(p, 0.95),
                    mean_abs_change=np.abs(change).mean(),
                    rms_change=np.sqrt(np.mean(change**2)),
                )
            )
            for policy, score in {
                "random": tie,
                "uncertainty": p * (1 - p),
                "disagreement": disagreement,
                "ood": novelty,
            }.items():
                for budget in cfg["budgets"]:
                    flag = referral(score, tie, budget)
                    keep = ~flag
                    review.append(
                        dict(
                            **key,
                            policy=policy,
                            budget=budget,
                            flagged=flag.sum(),
                            coverage=keep.mean(),
                            retained_brier=err[keep].mean(),
                            retained_auroc=roc_auc_score(actual[keep], p[keep]),
                            reviewed_brier=err[flag].mean(),
                            loss_share=err[flag].sum() / err.sum(),
                            positive_share=actual[flag].sum() / actual.sum(),
                        )
                    )
    return pd.DataFrame(rows), pd.DataFrame(review)


def study(cfg):
    parent = json.loads(Path(cfg["parent"]).read_text())
    train, test = e04.split(e04.load(parent), parent)
    with threadpool_limits(limits=1):
        results, review = benchmark(train, test, parent["features"], e04.models(parent), cfg)
    guard = narrative()
    subset = results[results.model == "spline_logistic"]
    svg = evidence.panels(
        "Spline logistic under input stress",
        "Retrospective OOT · the LTV shift resamples intact rows · dispersion is the PD SD",
        [
            ("Brier score", subset.scenario, subset.brier, ".6f"),
            ("Prediction dispersion", subset.scenario, subset.sd_pd, ".2%"),
        ],
    )
    files = [
        cfg["parent"],
        parent["source"],
        "research/experiments/e04.py",
        "src/ifrs9/reporting/generator.py",
        "src/ifrs9/reporting/context.py",
        *sorted(Path().glob(parent["monthly"])),
        *sorted(Path().glob(parent["static"])),
    ]
    return (
        {
            "perturbation_robustness": results,
            "abstention_tradeoff": review,
            "narrative_guardrail_audit": guard,
        },
        ("e09_robustness", svg),
        files,
        dict(sklearn=sklearn.__version__, train=len(train), test=len(test)),
    )


if __name__ == "__main__":
    evidence.cli(__file__, study)
