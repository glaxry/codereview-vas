import pytest

from tools.capacity_model import CapacityInputs, estimate_bytes


def test_capacity_estimate_is_hand_recomputable() -> None:
    inputs = CapacityInputs(
        tasks_per_month=10_000,
        events_per_task=50,
        event_json_bytes=2_048,
        artifacts_per_task=20,
        artifact_metadata_bytes=512,
        relational_bytes_per_task=4_096,
        retention_months=12,
    )

    assert estimate_bytes(inputs) == (1_167_360_000, 14_008_320_000)


def test_capacity_estimate_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="non-negative"):
        CapacityInputs(-1, 50, 2_048, 20, 512, 4_096, 12)
