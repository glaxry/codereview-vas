import json
from collections.abc import Mapping
from pathlib import Path
from typing import cast

from codereview_mas_contracts.enums import EventType

ROOT = Path(__file__).resolve().parents[3]
REGISTRY = ROOT / "packages" / "contracts" / "schemas" / "events" / "registry.json"


def test_registry_has_owner_and_schema_for_every_phase0_event() -> None:
    registry = cast(Mapping[str, object], json.loads(REGISTRY.read_text(encoding="utf-8")))
    entries = registry["events"]
    assert isinstance(entries, list)

    registered: set[str] = set()
    for item in entries:
        assert isinstance(item, dict)
        assert item["producer_owner"]
        assert item["producer_versions"]
        assert item["consumer_owners"]
        assert item["consumer_versions"]
        assert item["introduced"]
        assert "deprecated" in item
        assert "sunset" in item
        assert item["migration_notes"]
        assert item["examples"]
        schema_path = (REGISTRY.parent / str(item["schema"])).resolve()
        assert schema_path.is_file()
        for example in item["examples"]:
            assert (REGISTRY.parent / str(example)).resolve().is_file()
        registered.add(str(item["event_type"]))

    assert registered == {event_type.value for event_type in EventType}


def test_registry_has_stored_n_minus_one_n_compatibility_fixture() -> None:
    registry = cast(Mapping[str, object], json.loads(REGISTRY.read_text(encoding="utf-8")))
    fixtures = registry["compatibility_fixtures"]
    assert isinstance(fixtures, list)
    assert fixtures
    fixture = fixtures[0]
    assert isinstance(fixture, dict)
    assert fixture["previous_version"] == "1.0.0"
    assert fixture["current_version"] == "1.1.0"
    assert fixture["expected"] == "compatible"
