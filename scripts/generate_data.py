"""Generate and store reproducible seed data."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from perception.synthetic import generate_synthetic_data, load_grid_config


def main() -> None:
    """Write synthetic observations to the seed data directory."""

    config = load_grid_config()
    frame = generate_synthetic_data(config)
    Path("data/seed").mkdir(parents=True, exist_ok=True)
    frame.to_csv("data/seed/observations.csv", index=False)


if __name__ == "__main__":
    main()
