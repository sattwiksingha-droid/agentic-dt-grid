"""P4 feedback metrics and forecast adaptation tests."""

from agents.feedback import FeedbackAgent
from agents.forecast import ForecastAgent
from feedback.bias import BiasCorrector
from feedback.metrics import calculate_metrics


def test_metrics_and_bias_are_finite() -> None:
    """Forecast metrics must be finite and bias must be capped."""

    metrics = calculate_metrics([100.0, 110.0], [120.0, 130.0])

    assert metrics["mae"] == 20.0
    assert metrics["bias_correction_mw"] == 20.0
    assert metrics["rmse"] > 0.0


def test_feedback_changes_next_forecast(grid_config: dict) -> None:
    """A positive learned bias must modify the next forecast."""

    agent = ForecastAgent(grid_config)
    before = agent.forecast(agent_bias_placeholder := __import__("datetime").datetime.now(), 24)
    lesson = FeedbackAgent(BiasCorrector(learning_rate=1.0, cap_mw=50.0)).learn(
        [500.0] * 24, [550.0] * 24
    )
    agent.set_bias_correction(lesson.bias_correction_mw)
    after = agent.forecast(agent_bias_placeholder, 24)

    assert lesson.bias_correction_mw == 50.0
    assert after.demand_mw[0] > before.demand_mw[0]
