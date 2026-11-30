"""Evaluation scenario definitions and seed handling."""

SCENARIOS = (
    "base",
    "demand_increase",
    "wind_drop",
    "solar_cloud",
    "largest_generator_outage",
    "price_spike",
)


def fixed_seeds(count: int = 5) -> list[int]:
    """Return reproducible evaluation seeds based on project seed 42."""

    return [42 + index for index in range(count)]
