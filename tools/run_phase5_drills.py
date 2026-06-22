"""Run six fixture-only Phase 5 fault drills and persist auditable local evidence."""

import argparse
import json
from pathlib import Path

from codereview_mas_operations import DrillStatus, FaultScenario, run_drill


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path(".artifacts/phase5/drills.json"))
    args = parser.parse_args()
    state = {"injected": False}
    results = tuple(
        run_drill(
            scenario=scenario,
            hypothesis="the typed boundary isolates this injected fixture",
            expected="the expected failure is observable and recovery completes",
            inject=lambda: state.__setitem__("injected", True),
            verify=lambda: state["injected"],
            recover=lambda: state.__setitem__("injected", False),
        )
        for scenario in FaultScenario
    )
    payload = {
        "environment": "local-disposable-fixtures",
        "external_side_effects": False,
        "results": [result.model_dump(mode="json") for result in results],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    print(args.output)
    return 0 if all(result.status is DrillStatus.PASS for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
