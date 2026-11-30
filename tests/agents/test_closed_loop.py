"""P3 closed-loop, execution, persistence, and explanation tests."""

from agents.closed_loop import ClosedLoop
from execution.executor import Execution
from knowledge.database import GridDatabase
from schemas.dispatch import DispatchPlan


def test_closed_loop_runs_and_persists_approved_cycle(grid_config: dict, tmp_path) -> None:
    """One no-key cycle must execute and persist a plan, verdict, and explanation."""

    agents_config = {
        "planner": {"max_revisions": 3, "llm_model": "gemini-2.0-flash"},
    }
    database = GridDatabase(tmp_path / "p3.db")
    try:
        trace = ClosedLoop(grid_config, agents_config, database).run_cycle()
        assert trace["applied"] is True
        assert trace["plan"].schedule
        assert trace["explanation"]
        assert trace["verdict"].status == "APPROVED"
    finally:
        database.close()


def test_execution_rejects_unapproved_plan(grid_config: dict) -> None:
    """Execution must never mirror a plan when the verdict is rejected."""

    from datetime import datetime
    from uuid import uuid4

    from twin.representation import SystemRepresentation

    plan = DispatchPlan(
        plan_id=uuid4(),
        horizon_start=datetime.now(),
        schedule=[],
        rationale="Blocked test",
        expected_cost=0.0,
        risk_notes=[],
    )
    verdict = {
        "status": "REJECTED",
    }
    from types import SimpleNamespace

    verdict = SimpleNamespace(status="REJECTED")

    applied = Execution().apply(plan, verdict, SystemRepresentation(grid_config))

    assert applied is False
