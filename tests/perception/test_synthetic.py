"""Tests for synthetic data generation."""

from perception.synthetic import generate_synthetic_data


def test_synthetic_data_is_reproducible_and_exact(grid_config: dict) -> None:
    """The fixed seed must generate the same 720-hour frame."""

    first = generate_synthetic_data(grid_config)
    second = generate_synthetic_data(grid_config)

    assert len(first) == 720
    assert first.equals(second)


def test_synthetic_profiles_are_nonnegative(grid_config: dict) -> None:
    """All measured and forecast-like physical quantities must be nonnegative."""

    frame = generate_synthetic_data(grid_config)

    numeric_columns = [
        "demand_mw",
        "wind_speed_mps",
        "solar_irradiance_wm2",
        "rainfall_mm",
        "price_per_mwh",
    ]
    assert all((frame[column] >= 0).all() for column in numeric_columns)
