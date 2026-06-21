"""Reject structural wire breaks relative to the Git baseline schemas."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import cast

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "packages" / "contracts" / "schemas"


def _baseline(path: Path) -> Mapping[str, object] | None:
    relative = path.relative_to(ROOT).as_posix()
    result = subprocess.run(
        ("git", "show", f"HEAD:{relative}"),
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return None
    value = json.loads(result.stdout)
    if not isinstance(value, Mapping):
        raise ValueError(f"baseline schema is not an object: {relative}")
    return cast(Mapping[str, object], value)


def _string_set(value: object) -> frozenset[str]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        return frozenset()
    return frozenset(item for item in value if isinstance(item, str))


def _mapping(value: object) -> Mapping[str, object]:
    return cast(Mapping[str, object], value) if isinstance(value, Mapping) else {}


def compatibility_failures(
    previous: Mapping[str, object],
    current: Mapping[str, object],
    *,
    path: str = "$",
) -> tuple[str, ...]:
    failures: list[str] = []
    previous_type = previous.get("type")
    current_type = current.get("type")
    if previous_type is not None and current_type is not None and previous_type != current_type:
        failures.append(f"{path}: type changed from {previous_type!r} to {current_type!r}")

    removed_enum = _string_set(previous.get("enum")) - _string_set(current.get("enum"))
    if removed_enum:
        failures.append(f"{path}: enum values removed: {sorted(removed_enum)}")

    previous_required = _string_set(previous.get("required"))
    current_required = _string_set(current.get("required"))
    added_required = current_required - previous_required
    if added_required:
        failures.append(f"{path}: required properties added: {sorted(added_required)}")

    previous_properties = _mapping(previous.get("properties"))
    current_properties = _mapping(current.get("properties"))
    removed_properties = set(previous_properties) - set(current_properties)
    if removed_properties:
        failures.append(f"{path}: properties removed: {sorted(removed_properties)}")
    for name in sorted(set(previous_properties) & set(current_properties)):
        old_child = _mapping(previous_properties[name])
        new_child = _mapping(current_properties[name])
        failures.extend(
            compatibility_failures(old_child, new_child, path=f"{path}.properties.{name}")
        )

    previous_defs = _mapping(previous.get("$defs"))
    current_defs = _mapping(current.get("$defs"))
    removed_defs = set(previous_defs) - set(current_defs)
    if removed_defs:
        failures.append(f"{path}: definitions removed: {sorted(removed_defs)}")
    for name in sorted(set(previous_defs) & set(current_defs)):
        failures.extend(
            compatibility_failures(
                _mapping(previous_defs[name]),
                _mapping(current_defs[name]),
                path=f"{path}.$defs.{name}",
            )
        )

    for keyword in ("items",):
        old_child = _mapping(previous.get(keyword))
        new_child = _mapping(current.get(keyword))
        if old_child and new_child:
            failures.extend(compatibility_failures(old_child, new_child, path=f"{path}.{keyword}"))
    return tuple(failures)


def main() -> int:
    failures: list[str] = []
    for schema_path in sorted(SCHEMA_DIR.glob("*.v1.json")):
        previous = _baseline(schema_path)
        if previous is None:
            continue
        value = json.loads(schema_path.read_text(encoding="utf-8"))
        if not isinstance(value, Mapping):
            failures.append(f"{schema_path.name}: current schema is not an object")
            continue
        failures.extend(
            f"{schema_path.name}: {failure}"
            for failure in compatibility_failures(previous, cast(Mapping[str, object], value))
        )
    if failures:
        print("\n".join(failures))
        return 1
    print("contract compatibility: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
