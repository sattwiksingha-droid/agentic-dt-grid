"""Grid and operational typed models."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class HourlyObservation(BaseModel):
    """One validated hourly grid observation."""

    timestamp: datetime
    demand_mw: float = Field(ge=0.0)
    wind_speed_mps: float = Field(ge=0.0)
    solar_irradiance_wm2: float = Field(ge=0.0)
    rainfall_mm: float = Field(ge=0.0)
    price_per_mwh: float = Field(ge=0.0)

    @field_validator(
        "demand_mw", "wind_speed_mps", "solar_irradiance_wm2", "rainfall_mm", "price_per_mwh"
    )
    @classmethod
    def reject_non_finite(cls, value: float) -> float:
        """Reject NaN and infinite numeric values."""

        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError("numeric values must be finite")
        return value


class ConsumerStatus(BaseModel):
    """Demand report produced by a consumer agent."""

    consumer_id: str = Field(min_length=1)
    consumer_class: str
    demand_mw: list[float]
    flexibility_pct: float = Field(ge=0.0, le=100.0)


class GeneratorStatus(BaseModel):
    """Availability and limits reported by a generator agent."""

    generator_id: str = Field(min_length=1)
    generator_type: str
    capacity_mw: float = Field(gt=0.0)
    available_mw: list[float]
    marginal_cost_per_mwh: float = Field(ge=0.0)
    ramp_mw_per_hour: float = Field(ge=0.0)
    outage_flag: bool = False
