"""Perception entry point for validated synthetic or external observations."""

from pathlib import Path

import pandas as pd

from perception.cleaning import clean_observations
from perception.synthetic import generate_synthetic_data, load_grid_config
from schemas.grid import HourlyObservation


class Perception:
    """Ingest, clean, and validate hourly grid observations."""

    def __init__(self, config: dict | None = None) -> None:
        """Initialize perception from configuration or the default grid file."""

        self.config = config or load_grid_config()

    def ingest(self, frame: pd.DataFrame | None = None) -> list[HourlyObservation]:
        """Generate or clean observations and convert them to typed records."""

        source = generate_synthetic_data(self.config) if frame is None else frame
        cleaned = clean_observations(source)
        return [
            HourlyObservation(
                timestamp=row["timestamp"].to_pydatetime(),
                demand_mw=float(row["demand_mw"]),
                wind_speed_mps=float(row["wind_speed_mps"]),
                solar_irradiance_wm2=float(row["solar_irradiance_wm2"]),
                rainfall_mm=float(row["rainfall_mm"]),
                price_per_mwh=float(row["price_per_mwh"]),
            )
            for row in cleaned.to_dict("records")
        ]


def ingest_csv(path: str | Path) -> pd.DataFrame:
    """Read an external hourly CSV for later cleaning and validation."""

    frame = pd.read_csv(path)
    if "timestamp" not in frame:
        raise ValueError("CSV must contain a timestamp column")
    return frame
