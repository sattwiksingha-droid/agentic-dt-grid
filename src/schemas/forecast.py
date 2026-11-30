"""Forecast contracts."""

from datetime import datetime

from pydantic import BaseModel, Field


class ConfidenceInterval(BaseModel):
    """Half-width confidence intervals for forecast fields."""

    demand_mw: list[float]
    wind_mw: list[float]
    solar_mw: list[float]


class Forecast(BaseModel):
    """Validated 24-hour grid forecast."""

    horizon_start: datetime
    demand_mw: list[float] = Field(min_length=1)
    wind_mw: list[float] = Field(min_length=1)
    solar_mw: list[float] = Field(min_length=1)
    confidence_interval: ConfidenceInterval
