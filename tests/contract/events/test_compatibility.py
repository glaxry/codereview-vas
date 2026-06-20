from codereview_mas_events.compatibility import check_backward_compatible


def test_additive_optional_field_is_backward_compatible() -> None:
    previous = {
        "type": "object",
        "required": ["event_id"],
        "properties": {"event_id": {"type": "string"}},
    }
    current = {
        "type": "object",
        "required": ["event_id"],
        "properties": {
            "event_id": {"type": "string"},
            "producer_region": {"type": "string"},
        },
    }

    assert check_backward_compatible(previous, current) == ()


def test_required_field_and_type_changes_are_breaking() -> None:
    previous = {
        "type": "object",
        "required": ["event_id"],
        "properties": {"event_id": {"type": "string"}},
    }
    current = {
        "type": "object",
        "required": ["event_id", "attempt"],
        "properties": {
            "event_id": {"type": "integer"},
            "attempt": {"type": "integer"},
        },
    }

    failures = check_backward_compatible(previous, current)

    assert any("became required" in failure for failure in failures)
    assert any("type changed" in failure for failure in failures)


def test_removed_property_is_breaking() -> None:
    previous = {
        "type": "object",
        "properties": {"event_id": {"type": "string"}},
    }
    current = {"type": "object", "properties": {}}

    assert check_backward_compatible(previous, current) == ("$.event_id: property removed",)


def test_nested_definition_required_field_is_breaking() -> None:
    previous = {
        "type": "object",
        "$defs": {
            "Payload": {
                "type": "object",
                "required": ["task_id"],
                "properties": {"task_id": {"type": "string"}},
            }
        },
        "properties": {"data": {"$ref": "#/$defs/Payload"}},
    }
    current = {
        "type": "object",
        "$defs": {
            "Payload": {
                "type": "object",
                "required": ["task_id", "result"],
                "properties": {
                    "task_id": {"type": "string"},
                    "result": {"type": "string"},
                },
            }
        },
        "properties": {"data": {"$ref": "#/$defs/Payload"}},
    }

    failures = check_backward_compatible(previous, current)

    assert failures == ("$.$defs.Payload: optional properties became required: ['result']",)


def test_literal_or_reference_change_is_breaking() -> None:
    previous = {
        "type": "object",
        "properties": {
            "event_type": {"const": "event.v1"},
            "data": {"$ref": "#/$defs/PayloadV1"},
        },
    }
    current = {
        "type": "object",
        "properties": {
            "event_type": {"const": "event.v2"},
            "data": {"$ref": "#/$defs/PayloadV2"},
        },
    }

    failures = check_backward_compatible(previous, current)

    assert any("const changed" in failure for failure in failures)
    assert any("$ref changed" in failure for failure in failures)
