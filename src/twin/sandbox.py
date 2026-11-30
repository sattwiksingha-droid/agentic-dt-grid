"""Digital-twin decision sandbox and stress-scenario evaluation."""

from copy import deepcopy

from schemas.dispatch import DispatchPlan
from schemas.twin import SimulationReport, StressResult
from twin.representation import SystemRepresentation


class DecisionSandbox:
    """Simulate proposed plans under base and stress operating conditions."""

    def __init__(self, representation: SystemRepresentation) -> None:
        """Initialize a sandbox around synchronized system state."""

        self.representation = representation

    def simulate(self, plan: DispatchPlan, scenario: str = "base") -> SimulationReport:
        """Run base and configured stress simulations for one plan."""

        stress_names = [
            "base",
            "demand_increase",
            "wind_drop",
            "solar_cloud",
            "largest_generator_outage",
            "price_spike",
        ]
        if scenario != "base":
            stress_names = [scenario]

        results = [self._run_scenario(plan, name) for name in stress_names]
        violations = [
            violation
            for result in results
            if not result.passed
            for violation in (
                result.capacity_violations
                + result.ramp_violations
                + result.energy_budget_violations
                + ([f"unmet demand {result.unmet_pct:.2f}%"] if result.unmet_pct > 2.0 else [])
            )
        ]
        base_result = results[0]
        return SimulationReport(
            plan_id=plan.plan_id,
            base_passed=base_result.passed,
            stress_results=results,
            violations=violations,
        )

    def _run_scenario(self, plan: DispatchPlan, scenario: str) -> StressResult:
        """Apply scenario modifiers and calculate typed safety metrics."""

        config = self.representation.config
        demand = deepcopy(self.representation.demand_mw[: len(plan.schedule)])
        wind = deepcopy(self.representation.wind_speed_mps[: len(plan.schedule)])
        solar = deepcopy(self.representation.solar_irradiance_wm2[: len(plan.schedule)])

        if scenario == "demand_increase":
            factor = 1.0 + config["stress"]["demand_increase_pct"] / 100.0
            demand = [value * factor for value in demand]
        if scenario == "wind_drop":
            wind = [value * (1.0 - config["stress"]["wind_drop_pct"] / 100.0) for value in wind]
        if scenario == "solar_cloud":
            factor = config["stress"]["solar_cloud_factor"]
            solar = [value * factor for value in solar]

        capacity_violations: list[str] = []
        ramp_violations: list[str] = []
        budget_violations: list[str] = []
        unmet: list[float] = []
        spilled: list[float] = []
        total_cost = 0.0
        hydro_used = 0.0
        prior: dict[str, float] | None = None

        for hour, hourly in enumerate(plan.schedule):
            load = demand[hour] if hour < len(demand) else 0.0
            available = self._availability(hour, hourly, wind, solar, scenario)
            supplied = 0.0
            for name, output in hourly.items():
                capacity = available.get(name, 0.0)
                if output < -1e-9 or output > capacity + 1e-6:
                    capacity_violations.append(
                        f"{scenario}: hour {hour} {name}={output:.3f}MW exceeds {capacity:.3f}MW"
                    )
                if prior is not None and config["optimizer"]["ramp_enabled"]:
                    ramp = config["generators"][name]["ramp_mw_per_hour"]
                    if abs(output - prior.get(name, 0.0)) > ramp + 1e-6:
                        ramp_violations.append(
                            f"{scenario}: hour {hour} {name} ramp limit exceeded"
                        )
                supplied += max(0.0, output)
                if name == "hydro":
                    hydro_used += max(0.0, output)

            residual = supplied - load
            unmet.append(max(0.0, -residual))
            spilled.append(max(0.0, residual))
            price_factor = (
                config["stress"]["price_spike_factor"] if scenario == "price_spike" else 1.0
            )
            for name, output in hourly.items():
                cost = config["generators"][name]["marginal_cost_per_mwh"]
                total_cost += output * cost * price_factor
            prior = dict(hourly)

        hydro_budget = config["generators"]["hydro"]["daily_energy_budget_mwh"] * max(
            1, len(plan.schedule) // 24
        )
        if config["optimizer"]["hydro_budget_enabled"] and hydro_used > hydro_budget + 1e-6:
            budget_violations.append(
                f"{scenario}: hydro budget exceeded by {hydro_used - hydro_budget:.3f}MWh"
            )

        total_demand = sum(demand)
        unmet_mw = sum(unmet)
        unmet_pct = 100.0 * unmet_mw / total_demand if total_demand > 0.0 else 0.0
        threshold = config["safety"]["unmet_demand_threshold_pct"]
        passed = (
            unmet_pct <= threshold
            and not capacity_violations
            and not ramp_violations
            and not budget_violations
        )
        return StressResult(
            scenario=scenario,
            unmet_mw=unmet,
            spilled_mw=spilled,
            unmet_pct=unmet_pct,
            capacity_violations=capacity_violations,
            ramp_violations=ramp_violations,
            energy_budget_violations=budget_violations,
            cost=total_cost,
            passed=passed,
        )

    def _availability(
        self,
        hour: int,
        hourly: dict[str, float],
        wind: list[float],
        solar: list[float],
        scenario: str,
    ) -> dict[str, float]:
        """Calculate per-generator availability for a scenario."""

        config = self.representation.config
        available: dict[str, float] = {}
        for name, settings in config["generators"].items():
            available[name] = settings["capacity_mw"]
        if hour < len(wind):
            available["wind"] = min(
                available["wind"],
                from_wind(wind[hour], available["wind"]),
            )
        if hour < len(solar):
            available["solar"] = min(
                available["solar"],
                solar[hour] / 1000.0 * available["solar"],
            )
        if scenario == "largest_generator_outage":
            available["wind"] = 0.0
        return available


def from_wind(wind_speed_mps: float, capacity_mw: float) -> float:
    """Convert one wind-speed value to available MW for twin checks."""

    fraction = max(0.0, min(1.0, (wind_speed_mps - 3.0) / 10.0))
    return capacity_mw * fraction
