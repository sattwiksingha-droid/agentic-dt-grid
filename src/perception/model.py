"""Grid model summary and availability calculations."""

from dataclasses import dataclass


@dataclass(frozen=True)
class GeneratorParameters:
    """Immutable configuration for one generator type."""

    generator_id: str
    capacity_mw: float
    marginal_cost_per_mwh: float
    ramp_mw_per_hour: float


@dataclass(frozen=True)
class GridModel:
    """Immutable P1 representation of configured generator assets."""

    generators: tuple[GeneratorParameters, ...]

    @classmethod
    def from_config(cls, config: dict) -> "GridModel":
        """Build generator parameters from validated grid configuration."""

        values = []
        for generator_id, settings in config["generators"].items():
            values.append(
                GeneratorParameters(
                    generator_id=generator_id,
                    capacity_mw=float(settings["capacity_mw"]),
                    marginal_cost_per_mwh=float(settings["marginal_cost_per_mwh"]),
                    ramp_mw_per_hour=float(settings["ramp_mw_per_hour"]),
                )
            )
        return cls(generators=tuple(values))

    def total_capacity_mw(self) -> float:
        """Return configured installed capacity across all generators."""

        return sum(generator.capacity_mw for generator in self.generators)
