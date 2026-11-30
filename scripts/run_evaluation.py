"""Run reproducible P6 three-method grid evaluation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from agents.closed_loop import ClosedLoop
from agents.feedback import FeedbackAgent
from agents.forecast import ForecastAgent
from evaluation.scenarios import fixed_seeds
from knowledge.database import GridDatabase
from optimizer.economic_dispatch import EconomicDispatch
from optimizer.merit_order import MeritOrderDispatch
from perception.ingest import Perception
from perception.synthetic import generate_synthetic_data, load_grid_config


def metrics_for(result) -> dict[str, float]:
    """Summarize one dispatch result by cost, unmet, spill, and renewable share."""

    unmet = sum(result.unmet_mw)
    spilled = sum(result.spilled_mw)
    generation = sum(sum(hour.values()) for hour in result.schedule)
    renewable = sum(hour.get("wind", 0.0) + hour.get("solar", 0.0) for hour in result.schedule)
    return {
        "total_cost": float(result.total_cost),
        "unmet_mwh": float(unmet),
        "spilled_mwh": float(spilled),
        "renewable_share": float(renewable / generation) if generation else 0.0,
    }


def main() -> None:
    """Evaluate three methods across scenarios and five fixed seeds."""

    base_config = load_grid_config()
    agents_config = {"planner": {"max_revisions": 3, "llm_model": "gemini-2.0-flash"}}
    output_dir = Path("data/results")
    output_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []

    for seed in fixed_seeds():
        config = dict(base_config)
        config["seed"] = seed
        frame = generate_synthetic_data(config)
        observations = Perception(config).ingest(frame)
        demand = [item.demand_mw for item in observations[:24]]
        wind = [item.wind_speed_mps for item in observations[:24]]
        solar = [item.solar_irradiance_wm2 for item in observations[:24]]

        merit = MeritOrderDispatch(config).solve(demand, wind, solar)
        economic = EconomicDispatch(config).solve(demand, wind, solar)

        forecast = ForecastAgent(config).forecast(observations[0].timestamp, 24)
        lesson = FeedbackAgent().learn(forecast.demand_mw, demand)
        forecast_mape = lesson.mape

        methods = (("merit_order", merit), ("optimizer", economic))
        for method, result in methods:
            measured = metrics_for(result)
            rows.append(
                {
                    "seed": seed,
                    "method": method,
                    "scenario": "base",
                    **measured,
                    "unsafe_plans_caught": 0,
                    "revisions_needed": 0,
                    "forecast_mape": float(forecast_mape),
                }
            )

        database = GridDatabase(output_dir / f"evaluation_{seed}.db")
        try:
            trace = ClosedLoop(config, agents_config, database).run_cycle()
            plan = trace["plan"]
            verdict = trace["verdict"]
            unmet = sum(sum(result.unmet_mw) for result in verdict.stress_results)
            spilled = sum(sum(result.spilled_mw) for result in verdict.stress_results)
            generation = sum(sum(hour.values()) for hour in plan.schedule)
            renewable = sum(
                hour.get("wind", 0.0) + hour.get("solar", 0.0) for hour in plan.schedule
            )
            rows.append(
                {
                    "seed": seed,
                    "method": "agentic_dt",
                    "scenario": "base",
                    "total_cost": float(plan.expected_cost),
                    "unmet_mwh": float(unmet),
                    "spilled_mwh": float(spilled),
                    "renewable_share": float(renewable / generation) if generation else 0.0,
                    "unsafe_plans_caught": int(verdict.status != "APPROVED"),
                    "revisions_needed": int(trace.get("revisions", 0)),
                    "forecast_mape": float(forecast_mape),
                }
            )
        finally:
            database.close()

    frame = pd.DataFrame(rows)
    frame.to_csv(output_dir / "results.csv", index=False)
    numeric = [
        "seed",
        "total_cost",
        "unmet_mwh",
        "spilled_mwh",
        "renewable_share",
        "unsafe_plans_caught",
        "revisions_needed",
        "forecast_mape",
    ]
    summary = frame.groupby(["method", "scenario"])[numeric].agg(["mean", "std"])
    summary.to_csv(output_dir / "summary_mean_std.csv")

    try:
        import plotly.express as px

        plot = px.box(
            frame, x="method", y="total_cost", color="method", title="Five-Seed Total Cost"
        )
        plot.write_html(output_dir / "cost_comparison.html")
        unmet_plot = px.box(
            frame, x="method", y="unmet_mwh", color="method", title="Five-Seed Unmet Demand"
        )
        unmet_plot.write_html(output_dir / "unmet_comparison.html")
    except ImportError:
        return


if __name__ == "__main__":
    main()
