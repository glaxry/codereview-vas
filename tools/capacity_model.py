"""Recomputable Phase 0 relational capacity estimate."""

import argparse
from dataclasses import dataclass


@dataclass(frozen=True)
class CapacityInputs:
    tasks_per_month: int
    events_per_task: int
    event_json_bytes: int
    artifacts_per_task: int
    artifact_metadata_bytes: int
    relational_bytes_per_task: int
    retention_months: int

    def __post_init__(self) -> None:
        if any(value < 0 for value in self.__dict__.values()):
            raise ValueError("capacity inputs must be non-negative")
        if self.retention_months < 1:
            raise ValueError("retention_months must be at least 1")


def estimate_bytes(inputs: CapacityInputs) -> tuple[int, int]:
    monthly = inputs.tasks_per_month * (
        inputs.events_per_task * inputs.event_json_bytes
        + inputs.artifacts_per_task * inputs.artifact_metadata_bytes
        + inputs.relational_bytes_per_task
    )
    return monthly, monthly * inputs.retention_months


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks-per-month", type=int, required=True)
    parser.add_argument("--events-per-task", type=int, required=True)
    parser.add_argument("--event-json-bytes", type=int, required=True)
    parser.add_argument("--artifacts-per-task", type=int, required=True)
    parser.add_argument("--artifact-metadata-bytes", type=int, required=True)
    parser.add_argument("--relational-bytes-per-task", type=int, required=True)
    parser.add_argument("--retention-months", type=int, required=True)
    args = parser.parse_args()
    monthly, retained = estimate_bytes(CapacityInputs(**vars(args)))
    print(f"monthly_db_bytes={monthly}")
    print(f"retained_db_bytes={retained}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
