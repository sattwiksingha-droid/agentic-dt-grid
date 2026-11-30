"""Live model of generation, demand, and configured grid assets."""

from collections.abc import Iterable
from copy import deepcopy

from schemas.grid import HourlyObservation


class SystemRepresentation:
    """Maintain the live, synchronized state used by the digital twin."""

    def __init__(self, config: dict) -> None:
        """Initialize a representation from immutable grid configuration."""

        self.config = deepcopy(config)
        self.demand_mw: list[float] = []
        self.wind_speed_mps: list[float] = []
        self.solar_irradiance_wm2: list[float] = []
        self.price_per_mwh: list[float] = []
        self.executed_schedule: list[dict[str, float]] = []

    def sync(self, observations: Iterable[HourlyObservation]) -> None:
        """Replace live physical state with the latest perception records."""

        records = list(observations)
        self.demand_mw = [record.demand_mw for record in records]
        self.wind_speed_mps = [record.wind_speed_mps for record in records]
        self.solar_irradiance_wm2 = [record.solar_irradiance_wm2 for record in records]
        self.price_per_mwh = [record.price_per_mwh for record in records]

    def mirror(self, schedule: list[dict[str, float]]) -> None:
        """Mirror only an execution-approved dispatch schedule."""

        self.executed_schedule = deepcopy(schedule)

    def snapshot(self) -> dict:
        """Return a detached snapshot of the representation state."""

        return {
            "demand_mw": list(self.demand_mw),
            "wind_speed_mps": list(self.wind_speed_mps),
            "solar_irradiance_wm2": list(self.solar_irradiance_wm2),
            "price_per_mwh": list(self.price_per_mwh),
            "executed_schedule": deepcopy(self.executed_schedule),
        }
