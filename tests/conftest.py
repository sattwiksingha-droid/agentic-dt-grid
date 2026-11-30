"""Shared pytest fixtures."""

import pytest

from perception.synthetic import load_grid_config


@pytest.fixture(scope="session")
def grid_config() -> dict:
    """Load the project grid configuration once per test session."""

    return load_grid_config()
