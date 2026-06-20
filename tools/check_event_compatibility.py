"""Validate event registry coverage and adjacent schema compatibility."""

import json
from collections import defaultdict
from collections.abc import Mapping
from itertools import pairwise
from pathlib import Path
from typing import cast

from codereview_mas_contracts.enums import EventType
from codereview_mas_events import check_backward_compatible

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "packages" / "contracts" / "schemas" / "events" / "registry.json"


def _object(path: Path) -> Mapping[str, object]:
    return cast(Mapping[str, object], json.loads(path.read_text(encoding="utf-8")))


def main() -> int:
    document = _object(REGISTRY)
    raw_entries = document.get("events")
    if not isinstance(raw_entries, list):
        print("registry events must be a list")
        return 1

    failures: list[str] = []
    versions: defaultdict[str, list[tuple[str, Path]]] = defaultdict(list)
    registered: set[str] = set()
    for raw_entry in raw_entries:
        if not isinstance(raw_entry, Mapping):
            failures.append("registry entry must be an object")
            continue
        event_type = raw_entry.get("event_type")
        version = raw_entry.get("schema_artifact_version")
        schema_ref = raw_entry.get("schema")
        owner = raw_entry.get("producer_owner")
        producer_versions = raw_entry.get("producer_versions")
        consumers = raw_entry.get("consumer_owners")
        consumer_versions = raw_entry.get("consumer_versions")
        if not isinstance(event_type, str) or not event_type:
            failures.append("registry entry has missing event_type")
            continue
        if not isinstance(version, str) or not version:
            failures.append(f"{event_type}: schema artifact version is required")
            continue
        if not isinstance(schema_ref, str) or not schema_ref:
            failures.append(f"{event_type}: schema reference is required")
            continue
        if not isinstance(owner, str) or not owner:
            failures.append("registry entry has missing string metadata")
            continue
        if not isinstance(consumers, list) or not consumers:
            failures.append(f"{event_type}: consumer owners are required")
            continue
        if not isinstance(producer_versions, list) or not producer_versions:
            failures.append(f"{event_type}: producer versions are required")
        if not isinstance(consumer_versions, list) or not consumer_versions:
            failures.append(f"{event_type}: consumer versions are required")
        for metadata_name in ("introduced", "status", "migration_notes"):
            metadata_value = raw_entry.get(metadata_name)
            if not isinstance(metadata_value, str) or not metadata_value:
                failures.append(f"{event_type}: {metadata_name} is required")
        for lifecycle_name in ("deprecated", "sunset"):
            if lifecycle_name not in raw_entry:
                failures.append(f"{event_type}: {lifecycle_name} must be explicit")
        schema_path = (REGISTRY.parent / schema_ref).resolve()
        if not schema_path.is_file():
            failures.append(f"{event_type}: missing schema {schema_path.relative_to(ROOT)}")
            continue
        registered.add(event_type)
        versions[event_type].append((version, schema_path))
        examples = raw_entry.get("examples")
        if not isinstance(examples, list) or not examples:
            failures.append(f"{event_type}: examples are required")
        else:
            for example_ref in examples:
                if not isinstance(example_ref, str):
                    failures.append(f"{event_type}: example reference must be a string")
                    continue
                example_path = (REGISTRY.parent / example_ref).resolve()
                if not example_path.is_file():
                    failures.append(f"{event_type}: missing example {example_ref}")

    expected = {event_type.value for event_type in EventType}
    for missing in sorted(expected - registered):
        failures.append(f"missing registry entry: {missing}")
    for unexpected in sorted(registered - expected):
        failures.append(f"unknown registry entry: {unexpected}")

    for event_type, event_versions in versions.items():
        ordered = sorted(event_versions)
        for previous, current in pairwise(ordered):
            for failure in check_backward_compatible(_object(previous[1]), _object(current[1])):
                failures.append(f"{event_type} {previous[0]} -> {current[0]}: {failure}")

    raw_fixtures = document.get("compatibility_fixtures")
    if not isinstance(raw_fixtures, list) or not raw_fixtures:
        failures.append("registry compatibility_fixtures must contain an N-1/N case")
    else:
        for fixture in raw_fixtures:
            if not isinstance(fixture, Mapping):
                failures.append("compatibility fixture must be an object")
                continue
            previous_ref = fixture.get("previous_schema")
            current_ref = fixture.get("current_schema")
            expected_result = fixture.get("expected")
            if not isinstance(previous_ref, str) or not isinstance(current_ref, str):
                failures.append("compatibility fixture schema references are required")
                continue
            previous_path = (REGISTRY.parent / previous_ref).resolve()
            current_path = (REGISTRY.parent / current_ref).resolve()
            if not previous_path.is_file() or not current_path.is_file():
                failures.append(f"compatibility fixture has a missing schema: {fixture!r}")
                continue
            compatibility_failures = check_backward_compatible(
                _object(previous_path), _object(current_path)
            )
            if expected_result == "compatible" and compatibility_failures:
                failures.extend(
                    f"N-1/N fixture {previous_ref} -> {current_ref}: {failure}"
                    for failure in compatibility_failures
                )
            elif expected_result == "breaking" and not compatibility_failures:
                failures.append(
                    f"N-1/N fixture {previous_ref} -> {current_ref}: expected breaking change"
                )

    for failure in failures:
        print(failure)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
