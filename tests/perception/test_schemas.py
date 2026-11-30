"""Tests for P1 Pydantic contracts."""

from datetime import datetime

import pytest
from pydantic import ValidationError

from schemas.grid import HourlyObservation


def test_observation_rejects_negative_demand() -> None:
    """Negative physical demand must be rejected at the schema boundary."""

    with pytest.raises(ValidationError):
        HourlyObservation(
            timestamp=datetime.now(),
            demand_mw=-1.0,
            wind_speed_mps=3.0,
            solar_irradiance_wm2=100.0,
            rainfall_mm=0.0,
            price_per_mwh=50.0,
        )
