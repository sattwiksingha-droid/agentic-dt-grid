"""Feedback agent contract."""

from feedback.bias import BiasCorrector
from feedback.metrics import calculate_metrics
from schemas.agents import Lesson


class FeedbackAgent:
    """Calculate forecast lessons and update bias correction."""

    def __init__(self, bias_corrector: BiasCorrector | None = None) -> None:
        """Initialize feedback with a bias corrector."""

        self.bias_corrector = bias_corrector or BiasCorrector()

    def learn(self, predicted: list[float], actual: list[float]) -> Lesson:
        """Return typed forecast lesson and update forecast bias."""

        metrics = calculate_metrics(predicted, actual)
        corrected = self.bias_corrector.update(metrics["bias_correction_mw"])
        return Lesson(
            mae=metrics["mae"],
            mape=metrics["mape"],
            rmse=metrics["rmse"],
            bias_correction_mw=corrected,
            note="Forecast bias updated from actual demand observations.",
        )
