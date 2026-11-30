# Agentic-DT Smart Grid

A complete Python 3.11+ prototype combining agentic AI, economic dispatch, and a digital twin for a synthetic smart grid.

## Features

- 30-day reproducible hourly synthetic data
- Pydantic agent and digital-twin contracts
- Merit-order and economic-dispatch baselines
- Gemini planner with deterministic no-key fallback
- Typed twin stress testing and approval-gated execution
- SQLite decisions, explanations, and forecast feedback
- Streamlit dashboard and operator chat
- Five-seed P6 evaluation with interactive plots

## Setup

```powershell
cd c:\project\agentic_dt_grid
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install streamlit==1.41.1 plotly==5.24.1
python -m pip install -e .
```

Copy `.env.example` to `.env`. Gemini is optional; if `GOOGLE_API_KEY` is absent, the deterministic fallback is used.

## Run

```powershell
make test
make eval
make run
```

Direct alternatives:

```powershell
python -m pytest
python scripts/run_evaluation.py
python -m streamlit run app/streamlit_app.py
```

Open `http://localhost:8501`.

## Dashboard

Select a scenario and click **Run decision cycle**. The dashboard shows demand versus generation, unmet/spill markers, renewable share, expected cost, twin results, agent reasoning, and operator explanations.

## Evaluation outputs

- `data/results/results.csv`
- `data/results/summary_mean_std.csv`
- `data/results/cost_comparison.html`
- `data/results/unmet_comparison.html`

Evaluation compares merit-order, optimizer, and Agentic-DT across seeds 42–46.

## Architecture

```mermaid
flowchart LR
    P[Perception] --> SR[System Representation]
    P --> F[Forecast Agent]
    SR --> DT[Decision Sandbox]
    F --> PL[Planner Agent]
    PL --> CO[DT Coordinator]
    CO -->|APPROVED| EX[Execution]
    CO -->|REJECTED / REVISE| PL
    EX --> FB[Feedback Agent]
    FB --> SR
    EX --> DB[(SQLite)]
```

## Reproducibility

Seed 42 is configurable in `config/grid.yaml`. Evaluation seeds are 42–46. Dispatch parameters and safety thresholds are loaded from YAML.
