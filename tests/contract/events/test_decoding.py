from codereview_mas_events.decoding import decode_event

from tools.sample_contracts import TASK_CREATED


def test_consumer_ignores_additive_unknown_fields() -> None:
    payload = TASK_CREATED.model_dump(mode="json")
    payload["producer_region"] = "local"
    data = payload["data"]
    assert isinstance(data, dict)
    data["future_optional_field"] = "ignored"

    assert decode_event(payload) == TASK_CREATED
