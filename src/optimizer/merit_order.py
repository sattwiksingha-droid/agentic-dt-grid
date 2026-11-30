"""Rule-based merit-order dispatch baseline."""

from optimizer.model import DispatchResult, solar_power_mw, wind_power_mw


class MeritOrderDispatch:
    """Dispatch renewable and dispatchable units by marginal cost."""

    def __init__(self, config: dict) -> None:
        """Initialize the baseline from grid configuration."""

        self.config = config

    def solve(
        self,
        demand: list[float],
        wind_speed: list[float],
        irradiance: list[float],
    ) -> DispatchResult:
        """Return a capped, merit-ordered 24-hour or longer dispatch."""

        generator_config = self.config["generators"]
        wind = wind_power_mw(wind_speed, generator_config["wind"]["capacity_mw"])
        solar = solar_power_mw(irradiance, generator_config["solar"]["capacity_mw"])
        hydro_budget = generator_config["hydro"]["daily_energy_budget_mwh"]
        hydro_budget *= max(1, len(demand) // 24)

        schedule: list[dict[str, float]] = []
        unmet: list[float] = []
        spilled: list[float] = []
        total_cost = 0.0

        for hour, load in enumerate(demand):
            remaining = load
            hourly: dict[str, float] = {}
            renewable = {"wind": wind[hour], "solar": solar[hour]}

            hourly["wind"] = renewable["wind"]
            hourly["solar"] = renewable["solar"]
            remaining -= sum(renewable.values())

            hydro_cap = min(
                generator_config["hydro"]["capacity_mw"],
                max(0.0, hydro_budget),
            )
            hydro = min(max(0.0, remaining), hydro_cap)
            hydro_budget -= hydro
            hourly["hydro"] = hydro
            remaining -= hydro

            geo = min(max(0.0, remaining), generator_config["geothermal"]["capacity_mw"])
            hourly["geothermal"] = geo
            remaining -= geo

            unmet_mw = max(0.0, remaining)
            hourly_spill = max(0.0, remaining * -1.0)
            unmet.append(unmet_mw)
            spilled.append(hourly_spill)

            cost = sum(
                hourly[name] * generator_config[name]["marginal_cost_per_mwh"] for name in hourly
            )
            cost += unmet_mw * self.config["optimizer"]["unmet_penalty_per_mwh"]
            total_cost += cost
            schedule.append(hourly)

        return DispatchResult(schedule, unmet, spilled, total_cost)
