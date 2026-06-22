"""Generate or check deterministic Phase 5 local capacity evidence."""

import argparse
from pathlib import Path

from codereview_mas_capacity import (
    build_capacity_report,
    load_capacity_dataset,
    render_capacity_report,
)

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "config" / "capacity" / "phase5-local-measurements.json"
REPORT = ROOT / "docs" / "engineering" / "14-capacity" / "phase5-capacity-report.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered = render_capacity_report(build_capacity_report(load_capacity_dataset(DATASET)))
    if args.check:
        if not REPORT.is_file() or REPORT.read_text(encoding="utf-8") != rendered:
            print("Phase 5 capacity report drift")
            return 1
    else:
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
