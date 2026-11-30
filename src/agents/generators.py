"""Four typed generator status agents."""

from schemas.grid import GeneratorStatus


class GeneratorAgent:
    """Report one generator type's availability and limits."""

    def __init__(self, generator_id: str, settings: dict, availability: list[float]) -> None:
        """Initialize a generator status agent."""

        self.generator_id = generator_id
        self.settings = settings
        self.availability = list(availability)

    def report(self) -> GeneratorStatus:
        """Return typed generator status."""

        return GeneratorStatus(
            generator_id=f"generator_{self.generator_id}",
            generator_type=self.generator_id,
            capacity_mw=float(self.settings["capacity_mw"]),
            available_mw=self.availability,
            marginal_cost_per_mwh=float(self.settings["marginal_cost_per_mwh"]),
            ramp_mw_per_hour=float(self.settings["ramp_mw_per_hour"]),
            outage_flag=max(self.availability, default=0.0) <= 0.0,
        )
