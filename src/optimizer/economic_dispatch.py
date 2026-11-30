"""SciPy economic-dispatch implementation with spill and unmet variables."""

import numpy as np
from scipy.optimize import linprog

from optimizer.model import DispatchResult, solar_power_mw, wind_power_mw


class EconomicDispatch:
    """Solve constrained economic dispatch over the configured horizon."""

    def __init__(self, config: dict) -> None:
        """Initialize the optimizer from grid configuration."""

        self.config = config

    def solve(
        self,
        demand: list[float],
        wind_speed: list[float],
        irradiance: list[float],
        price_factor: float = 1.0,
        wind_availability_mw: list[float] | None = None,
        solar_availability_mw: list[float] | None = None,
    ) -> DispatchResult:
        """Minimize cost while enforcing hourly and hydro constraints."""

        names = list(self.config["generators"])
        hours = len(demand)
        offsets = {name: index * hours for index, name in enumerate(names)}
        unmet_offset = len(names) * hours
        spill_offset = unmet_offset + hours
        variable_count = spill_offset + hours

        objective = np.zeros(variable_count)
        wind = wind_power_mw(wind_speed, self.config["generators"]["wind"]["capacity_mw"])
        solar = solar_power_mw(irradiance, self.config["generators"]["solar"]["capacity_mw"])
        available = self._availability(
            names, wind, solar, wind_availability_mw, solar_availability_mw
        )

        for name in names:
            cost = self.config["generators"][name]["marginal_cost_per_mwh"]
            objective[offsets[name] : offsets[name] + hours] = cost
        objective[unmet_offset : unmet_offset + hours] = self.config["optimizer"][
            "unmet_penalty_per_mwh"
        ]
        objective[spill_offset : spill_offset + hours] = self.config["optimizer"][
            "spill_penalty_per_mwh"
        ]

        bounds = [(0.0, 0.0) for _ in range(variable_count)]
        bounds = list(bounds)
        for name in names:
            for hour in range(hours):
                bounds[offsets[name] + hour] = (0.0, available[name][hour])
        for hour in range(hours):
            bounds[unmet_offset + hour] = (0.0, None)
            bounds[spill_offset + hour] = (0.0, None)

        equality = np.zeros((hours, variable_count))
        equality_rhs = np.asarray(demand, dtype=float)
        for hour in range(hours):
            for name in names:
                equality[hour, offsets[name] + hour] = 1.0
            equality[hour, unmet_offset + hour] = 1.0
            equality[hour, spill_offset + hour] = -1.0

        inequality, inequality_rhs = self._inequality_matrices(
            names, offsets, hours, variable_count
        )
        result = linprog(
            objective,
            A_ub=inequality,
            b_ub=inequality_rhs,
            A_eq=equality,
            b_eq=equality_rhs,
            bounds=bounds,
            method="highs",
        )
        if not result.success:
            raise RuntimeError(f"economic dispatch failed: {result.message}")

        schedule = [
            {name: float(result.x[offsets[name] + hour]) for name in names} for hour in range(hours)
        ]
        unmet = [float(result.x[unmet_offset + hour]) for hour in range(hours)]
        spilled = [float(result.x[spill_offset + hour]) for hour in range(hours)]
        return DispatchResult(schedule, unmet, spilled, float(result.fun))

    def _availability(
        self,
        names: list[str],
        wind: list[float],
        solar: list[float],
        wind_availability_mw: list[float] | None,
        solar_availability_mw: list[float] | None,
    ) -> dict:
        """Build hourly availability dictionaries for each generator."""

        result = {name: [] for name in names}
        for name in names:
            capacity = self.config["generators"][name]["capacity_mw"]
            if name == "wind":
                result[name] = wind_availability_mw if wind_availability_mw is not None else wind
            elif name == "solar":
                result[name] = solar_availability_mw if solar_availability_mw is not None else solar
            else:
                result[name] = [capacity] * len(wind)
        return result

    def _inequality_matrices(
        self,
        names: list[str],
        offsets: dict[str, int],
        hours: int,
        variable_count: int,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Build ramp and hydro-budget inequalities."""

        rows: list[np.ndarray] = []
        rhs: list[float] = []
        if self.config["optimizer"]["ramp_enabled"]:
            for name in names:
                ramp = self.config["generators"][name]["ramp_mw_per_hour"]
                for hour in range(1, hours):
                    row = np.zeros(variable_count)
                    row[offsets[name] + hour] = 1.0
                    row[offsets[name] + hour - 1] = -1.0
                    rows.append(row)
                    rhs.append(ramp)
                    row = np.zeros(variable_count)
                    row[offsets[name] + hour] = -1.0
                    row[offsets[name] + hour - 1] = 1.0
                    rows.append(row)
                    rhs.append(ramp)

        if self.config["optimizer"]["hydro_budget_enabled"]:
            row = np.zeros(variable_count)
            for hour in range(hours):
                row[offsets["hydro"] + hour] = 1.0
            rows.append(row)
            budget = self.config["generators"]["hydro"]["daily_energy_budget_mwh"]
            rhs.append(budget * max(1, hours // 24))

        if not rows:
            return np.empty((0, variable_count)), np.empty(0)
        return np.asarray(rows), np.asarray(rhs)
