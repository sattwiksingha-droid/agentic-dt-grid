"""Dispatch proposal contracts."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class DispatchPlan(BaseModel):
    """A proposed hourly generator dispatch schedule."""

    plan_id: UUID
    horizon_start: datetime
    schedule: list[dict[str, float]]
    rationale: str = Field(min_length=1)
    expected_cost: float = Field(ge=0.0)
    risk_notes: list[str]
