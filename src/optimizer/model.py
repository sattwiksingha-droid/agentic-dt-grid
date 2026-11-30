"""Shared dispatch data structures and resource conversion."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class DispatchResult:
    """Hourly dispatch and residual power variables."""

    schedule: list[dict[str, float]]
    unmet_mw: list[float]
    spilled_mw: list[float]
    total_cost: float


def wind_power_mw(wind_speed_mps: list[float], capacity_mw: float) -> list[float]:
    """Convert wind speed to bounded turbine power using a simple cubic curve."""

    speeds = np.asarray(wind_speed_mps, dtype=float)
    cut_in = 3.0
    rated = 13.0
    fraction = np.where(speeds < cut_in, 0.0, (speeds - cut_in) / (rated - cut_in))
    fraction = np.clip(fraction, 0.0, 1.0)
    return (capacity_mw * fraction).tolist()


def solar_power_mw(irradiance_wm2: list[float], capacity_mw: float) -> list[float]:
    """Convert irradiance to bounded solar power."""

    irradiance = np.asarray(irradiance_wm2, dtype=float)
    return np.clip(irradiance / 1000.0 * capacity_mw, 0.0, capacity_mw).tolist()


def max_residual(schedule: list[dict[str, float]], demand: list[float]) -> float:
    """Calculate the maximum absolute supply-demand residual."""

    residuals = []
    for hour, demand_mw in enumerate(demand):
        supplied = sum(schedule[hour].values())
        residuals.append(abs(supplied - demand_mw))
    return max(residuals, default=0.0)
