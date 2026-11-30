"""Tests for P2 digital-twin synchronization, sandbox, and coordination."""

from datetime import datetime
from uuid import uuid4

from perception.ingest import Perception
from schemas.dispatch import DispatchPlan
from twin.blackboard import CoordinationLayer
from twin.coordinator import DTCoordinator
from twin.representation import SystemRepresentation
from twin.sandbox import DecisionSandbox


def test_twin_sync_and_mirror(grid_config: dict) -> None:
    """The representation must synchronize perception and mirror approved execution."""

    observations = Perception(grid_config).ingest()
    representation = SystemRepresentation(grid_config)

    representation.sync(observations[:24])
    representation.mirror([{"hydro": 100.0}])

    assert len(representation.demand_mw) == 24
    assert representation.executed_schedule == [{"hydro": 100.0}]


def test_twin_rejects_capacity_exceeding_plan(grid_config: dict) -> None:
    """A plan that exceeds wind capacity must be rejected."""

    observations = Perception(grid_config).ingest()
    representation = SystemRepresentation(grid_config)
    representation.sync(observations[:24])
    plan = DispatchPlan(
        plan_id=uuid4(),
        horizon_start=datetime.now(),
        schedule=[
            {"wind": 1000.0, "solar": 0.0, "hydro": 0.0, "geothermal": 0.0} for _ in range(24)
        ],
        rationale="Unsafe test fixture",
        expected_cost=1000.0,
        risk_notes=["Capacity test"],
    )

    verdict = DTCoordinator(DecisionSandbox(representation)).evaluate(plan)

    assert verdict.status in {"REJECTED", "REVISE"}
    assert verdict.violations


def test_twin_reports_demand_stress_result(grid_config: dict) -> None:
    """Base and stress simulations must be present in every report."""

    observations = Perception(grid_config).ingest()
    representation = SystemRepresentation(grid_config)
    representation.sync(observations[:24])
    plan = DispatchPlan(
        plan_id=uuid4(),
        horizon_start=datetime.now(),
        schedule=[
            {name: 0.0 for name in ("wind", "solar", "hydro", "geothermal")} for _ in range(24)
        ],
        rationale="Zero-generation stress fixture",
        expected_cost=0.0,
        risk_notes=[],
    )

    report = DecisionSandbox(representation).simulate(plan)

    assert len(report.stress_results) == 6
    assert any(result.scenario == "demand_increase" for result in report.stress_results)


def test_typed_blackboard_accepts_contracts() -> None:
    """The coordination layer must store Pydantic messages keyed by cycle."""

    from datetime import datetime

    from schemas.agents import BlackboardMessage

    cycle_id = uuid4()
    message = BlackboardMessage(
        message_id=uuid4(),
        cycle_id=cycle_id,
        sender="test",
        recipient=None,
        kind="PERCEPTION",
        payload={"hours": 24},
        timestamp=datetime.now(),
    )
    blackboard = CoordinationLayer()

    blackboard.write(message)

    assert blackboard.read_kind(str(cycle_id), "PERCEPTION") == [message]
