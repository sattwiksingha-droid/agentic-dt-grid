"""P3 planner and agent contract tests."""

from datetime import datetime

from agents.forecast import ForecastAgent
from agents.planner import PlannerAgent
from llm.gemini_client import GeminiClient
from schemas.dispatch import DispatchPlan


def test_forecast_agent_returns_valid_contract(grid_config: dict) -> None:
    """Forecasting must produce 24 typed demand and renewable values."""

    forecast = ForecastAgent(grid_config).forecast(datetime.now(), 24)

    assert len(forecast.demand_mw) == 24
    assert len(forecast.wind_mw) == 24
    assert len(forecast.solar_mw) == 24


def test_fallback_planner_runs_without_api_key(grid_config: dict) -> None:
    """Fallback planning must return a valid DispatchPlan without credentials."""

    forecast = ForecastAgent(grid_config).forecast(datetime.now(), 24)
    planner = PlannerAgent(grid_config)

    plan = planner.propose(forecast, statuses=[], memory=[])

    assert isinstance(plan, DispatchPlan)
    assert len(plan.schedule) == 24


def test_malformed_llm_output_uses_fallback(grid_config: dict) -> None:
    """A mocked malformed Gemini response must be rejected in favor of fallback."""

    class MalformedClient(GeminiClient):
        def is_available(self) -> bool:
            return True

        def generate_json(self, prompt: str) -> str:
            return "not valid json"

    forecast = ForecastAgent(grid_config).forecast(datetime.now(), 24)
    plan = PlannerAgent(grid_config, MalformedClient()).propose(forecast, [], [])

    assert isinstance(plan, DispatchPlan)
    assert "fallback" in plan.rationale.lower()
