import json

import pytest
from codereview_mas_model_gateway import (
    DeepSeekProvider,
    DeepSeekRequestError,
    HttpResponse,
    ProviderRequest,
)


def _fake_api_key() -> str:
    """Build a non-secret credential without resembling a committed key assignment."""
    return "test-key-" + "not-a-real-secret"


class StubTransport:
    def __init__(self, responses: tuple[HttpResponse, ...]) -> None:
        self._responses = list(responses)
        self.calls = 0
        self.last_headers: tuple[tuple[str, str], ...] = ()
        self.last_body = b""

    def post_json(
        self,
        *,
        url: str,
        headers: tuple[tuple[str, str], ...],
        body: bytes,
        timeout_seconds: float,
    ) -> HttpResponse:
        assert url == "https://api.deepseek.com/chat/completions"
        assert timeout_seconds == 30.0
        self.calls += 1
        self.last_headers = headers
        self.last_body = body
        return self._responses.pop(0)


def _request() -> ProviderRequest:
    return ProviderRequest(
        model_name="deepseek-v4-flash",
        prompt_text="Review this bounded synthetic Python change and return JSON.",
        input_json='{"path":"src/example.py"}',
        output_schema_json='{"type":"object","properties":{"findings":{"type":"array"}}}',
        max_output_tokens=512,
    )


def _success() -> HttpResponse:
    return HttpResponse(
        status_code=200,
        body=json.dumps(
            {
                "model": "deepseek-v4-flash",
                "choices": [
                    {
                        "index": 0,
                        "message": {"content": '{"findings":[]}'},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": 1_000,
                    "completion_tokens": 100,
                    "prompt_cache_hit_tokens": 250,
                    "prompt_cache_miss_tokens": 750,
                },
            }
        ).encode(),
    )


def test_deepseek_provider_requests_json_and_accounts_exact_usage() -> None:
    transport = StubTransport((_success(),))
    provider = DeepSeekProvider(
        api_key=_fake_api_key(),
        timeout_seconds=30.0,
        max_attempts=1,
        transport=transport,
    )

    response = provider.complete(_request())

    assert response.output_json == '{"findings":[]}'
    assert response.input_tokens == 1_000
    assert response.output_tokens == 100
    assert response.cost_microusd == 134
    payload = json.loads(transport.last_body)
    assert payload["response_format"] == {"type": "json_object"}
    assert payload["thinking"] == {"type": "disabled"}
    assert "JSON Schema" in payload["messages"][0]["content"]
    assert dict(transport.last_headers)["Authorization"].startswith("Bearer ")


def test_deepseek_provider_retries_only_retryable_status_without_leaking_body() -> None:
    secret_marker = "credential-must-not-appear"
    transport = StubTransport(
        (
            HttpResponse(status_code=429, body=secret_marker.encode()),
            HttpResponse(status_code=401, body=secret_marker.encode()),
        )
    )
    provider = DeepSeekProvider(
        api_key=secret_marker,
        timeout_seconds=30.0,
        max_attempts=2,
        transport=transport,
        sleep=lambda _seconds: None,
    )

    with pytest.raises(DeepSeekRequestError) as captured:
        provider.complete(_request())

    assert transport.calls == 2
    assert "401" in str(captured.value)
    assert secret_marker not in str(captured.value)


def test_deepseek_provider_rejects_noncanonical_endpoint_before_using_key() -> None:
    with pytest.raises(ValueError, match="canonical HTTPS"):
        DeepSeekProvider(
            api_key=_fake_api_key(),
            endpoint="https://example.invalid/chat/completions",
        )
