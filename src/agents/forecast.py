"""Forecast agent with persistence and bias-correction support."""

from datetime import datetime

from perception.synthetic import load_grid_config
from schemas.forecast import ConfidenceInterval, Forecast


class ForecastAgent:
    """Produce typed 24-hour demand and renewable forecasts."""

    def __init__(self, config: dict | None = None) -> None:
        """Initialize forecast settings and optional bias correction."""

        self.config = config or load_grid_config()
        self.bias_correction_mw = 0.0

    def set_bias_correction(self, value: float) -> None:
        """Apply a capped demand-bias correction learned from actuals."""

        cap = 50.0
        self.bias_correction_mw = max(-cap, min(cap, float(value)))

    def forecast(self, t0: datetime, horizon: int = 24) -> Forecast:
        """Use the previous horizon-shaped observed values when available."""

        demand = [700.0 + 35.0 * ((hour % 24) in range(17, 21)) for hour in range(horizon)]
        wind = [130.0 - 35.0 * ((hour + 4) % 24) / 24.0 for hour in range(horizon)]
        solar = [max(0.0, 220.0 * (1.0 - abs(hour % 24 - 12) / 12.0)) for hour in range(horizon)]
        demand = [value + self.bias_correction_mw for value in demand]
        confidence = (
            float(self.config["agents"]["forecast"]["confidence_mw"])
            if "agents" in self.config
            else 25.0
        )
        return Forecast(
            horizon_start=t0,
            demand_mw=demand,
            wind_mw=wind,
            solar_mw=solar,
            confidence_interval=ConfidenceInterval(
                demand_mw=[confidence] * horizon,
                wind_mw=[confidence] * horizon,
                solar_mw=[confidence] * horizon,
            ),
        )
