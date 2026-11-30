"""Bias correction state for forecast adaptation."""


class BiasCorrector:
    """Apply capped exponential bias learning."""

    def __init__(self, learning_rate: float = 0.2, cap_mw: float = 50.0) -> None:
        """Initialize learning rate and bias cap."""

        self.learning_rate = learning_rate
        self.cap_mw = cap_mw
        self.bias_mw = 0.0

    def update(self, measured_bias_mw: float) -> float:
        """Blend measured bias into the current correction."""

        self.bias_mw = (1.0 - self.learning_rate) * self.bias_mw
        self.bias_mw += self.learning_rate * measured_bias_mw
        self.bias_mw = max(-self.cap_mw, min(self.cap_mw, self.bias_mw))
        return self.bias_mw
