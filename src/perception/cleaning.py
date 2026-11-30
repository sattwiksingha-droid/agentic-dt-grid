"""Validation and cleaning for perceived hourly grid records."""

import numpy as np
import pandas as pd

NUMERIC_COLUMNS = (
    "demand_mw",
    "wind_speed_mps",
    "solar_irradiance_wm2",
    "rainfall_mm",
    "price_per_mwh",
)


def clean_observations(
    frame: pd.DataFrame,
    outlier_z_threshold: float = 4.0,
) -> pd.DataFrame:
    """Interpolate missing values and clip extreme numeric outliers."""

    cleaned = frame.copy()
    cleaned["timestamp"] = pd.to_datetime(cleaned["timestamp"])
    cleaned = cleaned.set_index("timestamp").sort_index()

    for column in NUMERIC_COLUMNS:
        if column not in cleaned:
            raise ValueError(f"missing required column: {column}")
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")
        cleaned[column] = cleaned[column].interpolate(method="time").ffill().bfill()
        values = cleaned[column].to_numpy(dtype=float)
        std = float(np.std(values))
        mean = float(np.mean(values))
        if std > 0.0:
            lower = mean - outlier_z_threshold * std
            upper = mean + outlier_z_threshold * std
            cleaned[column] = cleaned[column].clip(lower=lower, upper=upper)

    if cleaned.index.has_duplicates:
        raise ValueError("timestamps must be unique")
    return cleaned.reset_index()
