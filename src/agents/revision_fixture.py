"""Deterministic unsafe-proposal fixture for guaranteed twin revision testing."""

from datetime import datetime
from uuid import uuid4

from schemas.dispatch import DispatchPlan


def unsafe_plan(forecast_start: datetime, horizon: int = 24) -> DispatchPlan:
    """Return a plan that intentionally violates capacity in stress tests."""

    return DispatchPlan(
        plan_id=uuid4(),
        horizon_start=forecast_start,
        schedule=[
            {"wind": 1000.0, "solar": 0.0, "hydro": 0.0, "geothermal": 0.0} for _ in range(horizon)
        ],
        rationale="Deterministic unsafe fixture used to demonstrate twin rejection.",
        expected_cost=1000.0,
        risk_notes=["Intentional capacity violation fixture"],
    )
