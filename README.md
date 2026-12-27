# Financial Risk Modelling and Trustworthy Artificial Intelligence Research Framework

The IFRS 9 Credit Risk Engine provides a common empirical setting for one question. **How can statistical learning, probabilistic reasoning, and trustworthy artificial intelligence improve financial risk modelling and decision-making under uncertainty?**

The [research axes](docs/research_axes.md) link statistical learning, uncertainty, model governance, human–AI collaboration and digital finance to the same experiments. The [alignment matrix](docs/research_alignment.md) identifies candidate research directions for Australian doctoral applications. The [delegation protocol](research/axis_04_human_ai/protocol.md) is a proposed simulation. Tokenisation remains a scoping extension. [E08 remains blocked](docs/e10_synthesis_report.md).

### Working paper drafts

|Paper|Question|Evidence|
|---|---|---|
|[WP1 · Probability calibration](papers/wp1/working_paper_1.pdf)|Does recalibration under temporal shift improve forecasts on the same loans?|[Manuscript](docs/working_paper_1_draft.md) · [Source hashes](papers/wp1/sources.sha256)|
|[WP2 · Mortgage workouts](papers/wp2/working_paper_2.pdf)|Which losses can be identified when recovery amounts are missing?|[Manuscript](docs/working_paper_2_draft.md) · [Source hashes](papers/wp2/sources.sha256)|
|[WP3 · Forecast robustness and human oversight](papers/wp3/working_paper_3.pdf)|When should a forecast or numerical claim trigger review?|[Manuscript](docs/working_paper_3_draft.md) · [Source hashes](papers/wp3/sources.sha256)|

## Research questions and evidence

Start with the [2023–2026 research guide](docs/research/README.md) and [prioritised roadmap](docs/research/research_roadmap.md). Before introducing a method, cite the relevant evidence and update the [literature matrix](docs/research/literature_matrix.csv). Preserve frozen baselines, run controlled experiments under the [design protocol](docs/research/experimental_design.md), log decisions and distinguish experimental results from independently validated models.

Does recalibration transfer across economic periods? When do flexible models justify their additional complexity? How do uncertainty and temporal drift propagate into staging and discounted losses?

**E01 completed · retrospective behavioural PD study.** A paired comparison on 362,695 Freddie Mac loans accounts for repeated quarterly observations within loans. From March 2022 through March 2025, the observed 12-month default rate was 0.607%.

|Forecast|Mean PD|Brier score|
|---|---:|---:|
|Raw logistic|0.472%|0.005883|
|Logistic recalibration|1.820%|0.006121|

The Brier increase was 0.000237 (loan-clustered 95% interval 0.000226 to 0.000248). The update overpredicted risk. Overlapping label windows limit prospective interpretation. The existing ECL workflow remains a demonstration pending component validation.

![Annual OOT results](reports/e01/rates.svg)

Read the [study and reproduction instructions](docs/methodology.md), [audit](docs/research_audit.md), [governance register](docs/model_governance.md) and [research log](docs/research_log.md). The [twelve-week agenda](docs/research_agenda.md) prioritises temporal refitting, recovery selection, interpretable challengers, survival analysis and vintage-aware stress testing. [Research alignment](docs/research_alignment.md) maps planned evidence to doctoral themes.

## Highlights

- Freddie Mac Source to Bronze ingestion and Bronze to Silver standardization.
- Gold point-in-time analytical mart with leakage-aware feature selection.
- Default definition, PD targets, temporal development sample factory, and logistic scorecards.
- Calibrated behavioural PD, lifetime PD, rating scale, transitions, and forward-looking PD scenarios.
- LGD, EAD, SICR/staging, ECL, Scenario Lab, monitoring, and Groq-backed report generation.
- Two application modes: `local_full` for research workflows and `cloud_demo` for public deployment.

## Architecture

```mermaid
flowchart LR
    A[Freddie Mac source files] --> B[Bronze]
    B --> C[Silver]
    C --> D[Gold PIT mart]
    D --> E[Scorecard / PD]
    D --> F[LGD]
    D --> G[EAD]
    E --> H[SICR / Staging]
    E --> I[Forward-looking PD]
    F --> J[ECL Engine]
    G --> J
    H --> J
    I --> J
    J --> K[Scenario Lab]
    E --> L[Monitoring]
    F --> L
    G --> L
    H --> L
    K --> M[Streamlit App]
    L --> M
    J --> M
    M --> N[Groq AI-assisted Reports]
```

## Data Source

The project is built around the Freddie Mac Single-Family Loan-Level Dataset. Source data is not included in this repository. Users must obtain it directly from Freddie Mac under the applicable terms of use:

https://www.freddiemac.com/research/datasets/sf-loanlevel-dataset

Local data zones are intentionally ignored by Git:

- `data/raw/`
- `data/bronze/`
- `data/silver/`
- `data/gold/`
- source ZIP/TXT files and Parquet loan-level artifacts

## Application Modes

Set the mode with `IFRS9_APP_MODE`.

### `local_full`

Default for local development. Supports full workflows where local data and artifacts exist:

- model training and recalibration;
- PD/LGD/EAD/SICR/ECL rebuilds;
- full Scenario Lab execution;
- local aggregate and loan-level artifacts.

### `cloud_demo`

Used for public Streamlit Community Cloud. Uses only compact aggregate artifacts under `deployment/` and does not require Freddie raw files, Bronze/Silver/Gold loan-level data, loan-level targets, staging, ECL snapshots, or scored rows.

In cloud mode, recalculation buttons are hidden or disabled with a clear message. Scenario Lab compares only packaged Baseline, Mild deterioration, and Severe deterioration aggregate results.

## Deployment Bundle

Build the public bundle with:

```bash
poetry run ifrs9 build-deployment-bundle
```

The bundle structure is:

```text
deployment/
├── manifest.json
├── portfolio/
├── scoring/
├── pd/
├── lgd/
├── ead/
├── sicr/
├── ecl/
├── scenarios/
└── monitoring/
```

The packaging step runs a safety audit and fails if prohibited loan-level files, absolute local paths, or secret-looking values are detected.

## Streamlit App

Launch locally:

```bash
poetry run streamlit run app/streamlit_app.py
```

Pages include:

- Overview
- Scoring Models
- PD
- LGD
- EAD
- SICR & Staging
- ECL
- Scenario Lab
- Model Monitoring
- Report Generator
- About / Methodology

## Groq AI-assisted Reporting

The Report Generator uses Groq Free Tier when configured:

```bash
GROQ_API_KEY=
ENABLE_LLM_REPORTING=true
```

Default model is configured in `config/reporting.yaml`:

```yaml
provider: groq
model: openai/gpt-oss-20b
reasoning_effort: low
max_output_tokens: 4000
```

The LLM never calculates PD, LGD, EAD, SICR, Stage, ECL, scenario results, or model metrics. It receives a compact `ReportContext` built from validated aggregate artifacts and returns structured narrative. Missing keys, rate limits, or provider failures fall back to deterministic template reporting.

## Local Setup

Install Poetry and dependencies with Python 3.11:

```bash
poetry install
```

Useful local commands:

```bash
poetry run ifrs9 ingest-freddie --all
poetry run ifrs9 build-silver --all
poetry run ifrs9 build-mart --all
poetry run ifrs9 build-targets --all
poetry run ifrs9 build-development-sample
poetry run ifrs9 train-scorecard --population behavioural
poetry run ifrs9 build-pd --scorecard-run behavioural_qe_v1
poetry run ifrs9 build-forward-looking --pd-run pd_behavioural_qe_v1
poetry run ifrs9 build-lgd
poetry run ifrs9 build-ead
poetry run ifrs9 build-staging
poetry run ifrs9 build-ecl
poetry run ifrs9 build-deployment-bundle
```

## Streamlit Community Cloud

Select Python 3.11 in Advanced Settings and configure secrets only in Streamlit Cloud:

```toml
GROQ_API_KEY=""
ENABLE_LLM_REPORTING=true
IFRS9_APP_MODE="cloud_demo"
```

Do not commit `.env` or `.streamlit/secrets.toml`.

## Testing

Run:

```bash
poetry check
poetry run ruff check .
poetry run pytest --cov=src/ifrs9
```

Historical strict `mypy` issues remain outside the deployment-critical path.

## Limitations

- This is a portfolio/research implementation, not a regulatory production platform.
- Freddie Mac public data does not include every contractual, servicing, or internal risk-management field used in production IFRS 9 systems.
- Baseline LGD is structural and macro-neutral in the ECL engine; rejected macro-LGD challengers remain documented.
- Stage 3 ECL uses an approximation where detailed default cashflow timing is unavailable.
- Monitoring thresholds are project thresholds, not regulatory limits.
