"""Deterministic synthetic smart-grid data generation."""

from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import yaml


def load_grid_config(path: str | Path = "config/grid.yaml") -> dict:
    """Load and return grid YAML configuration."""

    with Path(path).open("r", encoding="utf-8") as stream:
        return yaml.safe_load(stream)


def generate_synthetic_data(config: dict) -> pd.DataFrame:
    """Generate 30 days of reproducible hourly demand and weather data."""

    seed = int(config["seed"])
    rng = np.random.default_rng(seed)
    start = datetime.fromisoformat(config["simulation"]["start"])
    hours = int(config["horizon_hours"])
    timestamps = [start + timedelta(hours=index) for index in range(hours)]

    demand = _consumer_demand(config, rng, hours)
    solar = _solar_profile(config, rng, hours)
    wind_speed = (
        rng.weibull(
            config["generators"]["wind"]["weibull_shape"],
            hours,
        )
        * config["generators"]["wind"]["weibull_scale_mps"]
    )
    rainfall = np.clip(rng.gamma(1.2, 0.45, hours), 0.0, 20.0)
    price = _price_profile(config, rng, timestamps)

    return pd.DataFrame(
        {
            "timestamp": timestamps,
            "demand_mw": demand,
            "wind_speed_mps": wind_speed,
            "solar_irradiance_wm2": solar,
            "rainfall_mm": rainfall,
            "price_per_mwh": price,
        }
    )


def _consumer_demand(config: dict, rng: np.random.Generator, hours: int) -> np.ndarray:
    """Combine four synthetic consumer profile classes."""

    start = np.datetime64(config["simulation"]["start"])
    timestamps = start + np.arange(hours).astype("timedelta64[h]")
    hour = np.asarray(timestamps.astype("datetime64[h]").astype(object), dtype="datetime64[h]")
    hour_of_day = hour.astype("datetime64[h]").astype("int64") % 24
    weekday = (
        np.arange(hours) // 24
        + np.datetime64(config["simulation"]["start"]).astype("datetime64[D]").astype("int64") % 7
    ) % 7
    weekend = weekday >= 5

    profile = config["consumers"]
    households = profile["households"]
    household = households["base_mw"] + households["peak_mw"] * (
        np.exp(-((hour_of_day - 7) ** 2) / 8) + np.exp(-((hour_of_day - 19) ** 2) / 8)
    )
    household *= np.where(weekend, households["weekend_factor"], 1.0)

    businesses = profile["businesses"]
    daytime = (hour_of_day >= 8) & (hour_of_day <= 18)
    business = businesses["base_mw"] + businesses["daytime_mw"] * daytime
    business *= np.where(weekend, businesses["weekend_factor"], 1.0)

    industries = profile["industries"]
    industry = np.full(hours, industries["base_mw"])

    public = profile["public_facilities"]
    public_load = np.where(
        (hour_of_day >= 8) & (hour_of_day <= 18),
        public["base_mw"] + public["daytime_mw"],
        public["base_mw"] + np.where(hour_of_day >= 18, public["evening_mw"], 0.0),
    )

    noise = sum(rng.normal(0.0, value["noise_std_mw"], hours) for value in profile.values())
    return np.clip(household + business + industry + public_load + noise, 0.0, None)


def _solar_profile(config: dict, rng: np.random.Generator, hours: int) -> np.ndarray:
    """Create a daylight bell curve with cloud-factor noise."""

    hour_of_day = np.arange(hours) % 24
    daylight = np.maximum(0.0, np.cos((hour_of_day - 12) * np.pi / 12))
    cloud = np.clip(rng.normal(0.75, 0.12, hours), 0.25, 1.0)
    irradiance = daylight * cloud * 950.0
    return np.clip(irradiance, 0.0, 950.0)


def _price_profile(
    config: dict, rng: np.random.Generator, timestamps: list[datetime]
) -> np.ndarray:
    """Create a simple daytime and evening price signal."""

    base = np.array([58.0 if 7 <= item.hour <= 21 else 38.0 for item in timestamps])
    noise = rng.normal(0.0, 4.0, len(timestamps))
    return np.clip(base + noise, 20.0, None)
