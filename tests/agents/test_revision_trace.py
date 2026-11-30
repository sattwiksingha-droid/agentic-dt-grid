"""Guaranteed reject/revise/approve integration trace."""

from datetime import datetime

from agents.closed_loop import ClosedLoop
from agents.revision_fixture import unsafe_plan
from knowledge.database import GridDatabase
from perception.ingest import Perception
from twin.coordinator import DTCoordinator
from twin.representation import SystemRepresentation
from twin.sandbox import DecisionSandbox


def test_fixture_is_rejected_and_fallback_is_approved(grid_config: dict, tmp_path) -> None:
    """Unsafe fixture must reject, followed by an approved fallback plan."""

    observations = Perception(grid_config).ingest()
    representation = SystemRepresentation(grid_config)
    representation.sync(observations[:24])
    coordinator = DTCoordinator(DecisionSandbox(representation))

    unsafe = unsafe_plan(datetime.now(), 24)
    rejected = coordinator.evaluate(unsafe)

    assert rejected.status in {"REJECTED", "REVISE"}
    assert rejected.violations

    agents_config = {"planner": {"max_revisions": 3, "llm_model": "gemini-2.0-flash"}}
    database = GridDatabase(tmp_path / "revision.db")
    try:
        trace = ClosedLoop(grid_config, agents_config, database).run_cycle()
        assert trace["verdict"].status == "APPROVED"
        assert trace["applied"] is True
        assert trace["explanation"]
    finally:
        database.close()
