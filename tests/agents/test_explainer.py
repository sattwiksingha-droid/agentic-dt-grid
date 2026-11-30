"""P3 explanation persistence tests."""

from agents.explainer import ExplainerAgent
from knowledge.database import GridDatabase


def test_explainer_reports_missing_decision(tmp_path) -> None:
    """Unknown decision IDs must receive a safe, non-empty explanation."""

    database = GridDatabase(tmp_path / "explain.db")
    try:
        explanation = ExplainerAgent().explain("missing", database.connection)
        assert "No stored explanation" in explanation
    finally:
        database.close()
