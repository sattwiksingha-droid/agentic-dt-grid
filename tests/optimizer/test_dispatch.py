"""Tests for P2 dispatch baselines and numerical invariants."""

from optimizer.economic_dispatch import EconomicDispatch
from optimizer.merit_order import MeritOrderDispatch
from perception.ingest import Perception


def test_merit_order_dispatch_returns_complete_schedule(grid_config: dict) -> None:
    """Merit-order dispatch must cover the full synthetic horizon."""

    observations = Perception(grid_config).ingest()
    demand = [record.demand_mw for record in observations[:24]]
    wind = [record.wind_speed_mps for record in observations[:24]]
    solar = [record.solar_irradiance_wm2 for record in observations[:24]]

    result = MeritOrderDispatch(grid_config).solve(demand, wind, solar)

    assert len(result.schedule) == 24
    assert all(
        set(hourly) == {"wind", "solar", "hydro", "geothermal"} for hourly in result.schedule
    )
    assert result.total_cost >= 0.0


def test_economic_dispatch_satisfies_hourly_balance(grid_config: dict) -> None:
    """Economic dispatch must satisfy generation plus residual equals demand."""

    observations = Perception(grid_config).ingest()
    demand = [record.demand_mw for record in observations[:24]]
    wind = [record.wind_speed_mps for record in observations[:24]]
    solar = [record.solar_irradiance_wm2 for record in observations[:24]]

    result = EconomicDispatch(grid_config).solve(demand, wind, solar)

    residual = max(
        abs(sum(hourly.values()) + result.unmet_mw[index] - result.spilled_mw[index] - load)
        for index, (hourly, load) in enumerate(zip(result.schedule, demand, strict=True))
    )
    assert residual <= 1e-6


def test_economic_dispatch_has_no_capacity_violations(grid_config: dict) -> None:
    """Every economic-dispatch output must respect generator capacity."""

    observations = Perception(grid_config).ingest()
    demand = [record.demand_mw for record in observations[:24]]
    wind = [record.wind_speed_mps for record in observations[:24]]
    solar = [record.solar_irradiance_wm2 for record in observations[:24]]

    result = EconomicDispatch(grid_config).solve(demand, wind, solar)
    for hour in result.schedule:
        for name, output in hour.items():
            assert output <= grid_config["generators"][name]["capacity_mw"] + 1e-6
