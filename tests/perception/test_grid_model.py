"""Tests for P1 grid-model configuration."""

from perception.model import GridModel


def test_grid_model_uses_configured_generators(grid_config: dict) -> None:
    """Grid model must expose all four configured generator types."""

    model = GridModel.from_config(grid_config)

    assert len(model.generators) == 4
    assert model.total_capacity_mw() == sum(
        settings["capacity_mw"] for settings in grid_config["generators"].values()
    )
