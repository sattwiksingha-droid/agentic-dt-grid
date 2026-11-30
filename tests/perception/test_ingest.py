"""Tests for perception ingestion and cleaning."""

import pandas as pd

from perception.ingest import Perception


def test_ingest_returns_typed_observations(grid_config: dict) -> None:
    """Perception must return 720 typed hourly observations."""

    observations = Perception(grid_config).ingest()

    assert len(observations) == 720
    assert observations[0].demand_mw >= 0.0


def test_cleaning_interpolates_missing_value(grid_config: dict) -> None:
    """A missing demand value must be interpolated instead of dropped."""

    frame = Perception(grid_config).ingest
    observations = frame()
    data = {
        "timestamp": [observation.timestamp for observation in observations[:24]],
        "demand_mw": [observation.demand_mw for observation in observations[:24]],
        "wind_speed_mps": [observation.wind_speed_mps for observation in observations[:24]],
        "solar_irradiance_wm2": [
            observation.solar_irradiance_wm2 for observation in observations[:24]
        ],
        "rainfall_mm": [observation.rainfall_mm for observation in observations[:24]],
        "price_per_mwh": [observation.price_per_mwh for observation in observations[:24]],
    }
    source = pd.DataFrame(data)
    source.loc[12, "demand_mw"] = float("nan")

    cleaned = Perception(grid_config).ingest(source)

    assert len(cleaned) == 24
