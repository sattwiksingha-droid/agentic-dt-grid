"""Run one P3/P4 no-key decision cycle."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import yaml

from agents.closed_loop import ClosedLoop
from knowledge.database import GridDatabase


def main() -> None:
    """Run and print only the measured cycle summary."""

    with open("config/grid.yaml", encoding="utf-8") as stream:
        grid_config = yaml.safe_load(stream)
    with open("config/agents.yaml", encoding="utf-8") as stream:
        agents_config = yaml.safe_load(stream)
    database = GridDatabase("data/grid.db")
    try:
        trace = ClosedLoop(grid_config, agents_config, database).run_cycle()
        print(trace["verdict"].model_dump_json())
    finally:
        database.close()


if __name__ == "__main__":
    main()
