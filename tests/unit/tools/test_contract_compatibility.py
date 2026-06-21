from tools.check_contract_compatibility import compatibility_failures


def test_compatibility_allows_optional_property_and_enum_addition() -> None:
    previous = {
        "type": "object",
        "properties": {"status": {"type": "string", "enum": ["open"]}},
        "required": ["status"],
    }
    current = {
        "type": "object",
        "properties": {
            "status": {"type": "string", "enum": ["open", "closed"]},
            "note": {"type": "string"},
        },
        "required": ["status"],
    }

    assert compatibility_failures(previous, current) == ()


def test_compatibility_rejects_removed_property_and_new_requirement() -> None:
    previous = {
        "type": "object",
        "properties": {"status": {"type": "string"}},
    }
    current = {
        "type": "object",
        "properties": {"replacement": {"type": "string"}},
        "required": ["replacement"],
    }

    failures = compatibility_failures(previous, current)

    assert "$: properties removed: ['status']" in failures
    assert "$: required properties added: ['replacement']" in failures
