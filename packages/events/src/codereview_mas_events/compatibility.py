"""Conservative JSON Schema compatibility checks for supported event schemas."""

from collections.abc import Mapping


def _mapping(value: object) -> Mapping[str, object] | None:
    return value if isinstance(value, Mapping) else None


def check_backward_compatible(
    previous: Mapping[str, object], current: Mapping[str, object]
) -> tuple[str, ...]:
    """Return breaking changes for the Phase 0 JSON Schema subset.

    The checker is intentionally conservative: removing a property, changing its
    type, or adding a newly required property is breaking. Adding an optional
    property is compatible because event consumers use tolerant decoding.
    """

    failures: list[str] = []
    _compare_schema(previous, current, "$", failures)
    return tuple(failures)


def _compare_schema(
    previous: Mapping[str, object],
    current: Mapping[str, object],
    path: str,
    failures: list[str],
) -> None:
    for keyword in ("$ref", "const", "format", "pattern"):
        previous_value = previous.get(keyword)
        current_value = current.get(keyword)
        if previous_value is not None and previous_value != current_value:
            failures.append(
                f"{path}: {keyword} changed from {previous_value!r} to {current_value!r}"
            )

    previous_type = previous.get("type")
    current_type = current.get("type")
    if previous_type != current_type:
        failures.append(f"{path}: type changed from {previous_type!r} to {current_type!r}")
        return

    previous_enum = previous.get("enum")
    current_enum = current.get("enum")
    if isinstance(previous_enum, list) and isinstance(current_enum, list):
        removed = set(previous_enum) - set(current_enum)
        if removed:
            failures.append(f"{path}: enum values removed: {sorted(removed)!r}")

    previous_properties = _mapping(previous.get("properties"))
    current_properties = _mapping(current.get("properties"))
    if previous_properties is not None:
        if current_properties is None:
            failures.append(f"{path}: object properties removed")
        else:
            previous_required = set(_string_list(previous.get("required")))
            current_required = set(_string_list(current.get("required")))
            newly_required = current_required - previous_required
            if newly_required:
                failures.append(
                    f"{path}: optional properties became required: {sorted(newly_required)!r}"
                )

            for name, previous_property in previous_properties.items():
                if name not in current_properties:
                    failures.append(f"{path}.{name}: property removed")
                    continue
                previous_child = _mapping(previous_property)
                current_child = _mapping(current_properties[name])
                if previous_child is not None and current_child is not None:
                    _compare_schema(previous_child, current_child, f"{path}.{name}", failures)

    _compare_definitions(previous, current, path, failures)
    for keyword in ("allOf", "anyOf", "oneOf"):
        _compare_schema_lists(previous, current, keyword, path, failures)


def _compare_definitions(
    previous: Mapping[str, object],
    current: Mapping[str, object],
    path: str,
    failures: list[str],
) -> None:
    previous_definitions = _mapping(previous.get("$defs"))
    if previous_definitions is None:
        return
    current_definitions = _mapping(current.get("$defs"))
    if current_definitions is None:
        failures.append(f"{path}: $defs removed")
        return
    for name, previous_definition in previous_definitions.items():
        if name not in current_definitions:
            failures.append(f"{path}.$defs.{name}: definition removed")
            continue
        previous_child = _mapping(previous_definition)
        current_child = _mapping(current_definitions[name])
        if previous_child is not None and current_child is not None:
            _compare_schema(previous_child, current_child, f"{path}.$defs.{name}", failures)


def _compare_schema_lists(
    previous: Mapping[str, object],
    current: Mapping[str, object],
    keyword: str,
    path: str,
    failures: list[str],
) -> None:
    previous_items = previous.get(keyword)
    if not isinstance(previous_items, list):
        return
    current_items = current.get(keyword)
    if not isinstance(current_items, list) or len(current_items) != len(previous_items):
        failures.append(f"{path}: {keyword} alternatives changed")
        return
    for index, previous_item in enumerate(previous_items):
        previous_child = _mapping(previous_item)
        current_child = _mapping(current_items[index])
        if previous_child is not None and current_child is not None:
            _compare_schema(
                previous_child,
                current_child,
                f"{path}.{keyword}[{index}]",
                failures,
            )


def _string_list(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(item for item in value if isinstance(item, str))
