"""Run the three requested controlled M3 physical sanity scenarios offline."""

import json

from app.engine.thermal.sanity import run_sanity_scenarios


def main() -> None:
    print(json.dumps(run_sanity_scenarios(), indent=2))


if __name__ == "__main__":
    main()
