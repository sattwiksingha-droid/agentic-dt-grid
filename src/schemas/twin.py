"""Digital-twin and coordination contracts."""

from uuid import UUID

from pydantic import BaseModel, Field


class StressResult(BaseModel):
    """Result of one stress scenario simulation."""

    scenario: str
    unmet_mw: list[float]
    spilled_mw: list[float]
    unmet_pct: float = Field(ge=0.0)
    capacity_violations: list[str]
    ramp_violations: list[str]
    energy_budget_violations: list[str]
    cost: float = Field(ge=0.0)
    passed: bool


class SimulationReport(BaseModel):
    """Combined base-case and stress-test report."""

    plan_id: UUID
    base_passed: bool
    stress_results: list[StressResult]
    violations: list[str]


class Verdict(BaseModel):
    """Typed coordination outcome for a proposed plan."""

    decision_id: UUID
    plan_id: UUID
    status: str
    violations: list[str]
    stress_results: list[StressResult]
    reason: str
