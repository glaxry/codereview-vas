"""Secret-safe DeepSeek OpenAI-format provider for explicit online runs."""

import json
import math
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Protocol, cast
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError

from .gateway import ProviderRequest, ProviderResponse


class DeepSeekProviderError(RuntimeError):
    """Base provider failure that never includes response bodies or credentials."""


class DeepSeekTransportError(DeepSeekProviderError):
    pass


class DeepSeekRequestError(DeepSeekProviderError):
    pass


class DeepSeekResponseError(DeepSeekProviderError):
    pass


@dataclass(frozen=True)
class HttpResponse:
    status_code: int
    body: bytes


class HttpTransport(Protocol):
    def post_json(
        self,
        *,
        url: str,
        headers: tuple[tuple[str, str], ...],
        body: bytes,
        timeout_seconds: float,
    ) -> HttpResponse: ...


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        request: urllib.request.Request,
        file_pointer: object,
        code: int,
        message: str,
        headers: object,
        new_url: str,
    ) -> None:
        del request, file_pointer, code, message, headers, new_url
        return None


class UrllibHttpTransport:
    """Small standard-library transport; redirects are rejected to protect the API key."""

    def __init__(self) -> None:
        self._opener = urllib.request.build_opener(_NoRedirect())

    def post_json(
        self,
        *,
        url: str,
        headers: tuple[tuple[str, str], ...],
        body: bytes,
        timeout_seconds: float,
    ) -> HttpResponse:
        request = urllib.request.Request(
            url=url,
            data=body,
            headers=dict(headers),
            method="POST",
        )
        try:
            with self._opener.open(request, timeout=timeout_seconds) as response:
                return HttpResponse(status_code=response.status, body=response.read())
        except urllib.error.HTTPError as error:
            return HttpResponse(status_code=error.code, body=error.read(1_000_000))
        except (TimeoutError, urllib.error.URLError, OSError) as error:
            raise DeepSeekTransportError("DeepSeek transport failed") from error


class _ProviderModel(BaseModel):
    model_config = ConfigDict(extra="ignore", strict=True, frozen=True)


class _Message(_ProviderModel):
    role: str
    content: str


class _ResponseFormat(_ProviderModel):
    type: str = "json_object"


class _Thinking(_ProviderModel):
    type: str = "disabled"


class _CompletionRequest(_ProviderModel):
    model: str
    messages: tuple[_Message, ...]
    response_format: _ResponseFormat
    max_tokens: int = Field(gt=0)
    stream: bool = False
    temperature: float = 0.0
    thinking: _Thinking = _Thinking()


class _ResponseMessage(_ProviderModel):
    content: str | None = None


class _Choice(_ProviderModel):
    index: int = Field(ge=0)
    message: _ResponseMessage
    finish_reason: str | None = None


class _Usage(_ProviderModel):
    prompt_tokens: int = Field(ge=0)
    completion_tokens: int = Field(ge=0)
    prompt_cache_hit_tokens: int | None = Field(default=None, ge=0)
    prompt_cache_miss_tokens: int | None = Field(default=None, ge=0)


class _CompletionResponse(_ProviderModel):
    model: str
    choices: list[_Choice] = Field(min_length=1, max_length=4)
    usage: _Usage


class DeepSeekPricing(_ProviderModel):
    price_date: date
    cache_hit_input_microusd_per_million: int = Field(ge=0)
    cache_miss_input_microusd_per_million: int = Field(ge=0)
    output_microusd_per_million: int = Field(ge=0)

    @classmethod
    def v4_flash_2026_06_22(cls) -> DeepSeekPricing:
        return cls(
            price_date=date(2026, 6, 22),
            cache_hit_input_microusd_per_million=2_800,
            cache_miss_input_microusd_per_million=140_000,
            output_microusd_per_million=280_000,
        )


class DeepSeekProvider:
    """JSON-only DeepSeek provider used only when an online caller opts in."""

    _retryable_statuses = frozenset({429, 500, 502, 503, 504})

    def __init__(
        self,
        *,
        api_key: str,
        endpoint: str = "https://api.deepseek.com/chat/completions",
        timeout_seconds: float = 120.0,
        max_attempts: int = 2,
        pricing: DeepSeekPricing | None = None,
        transport: HttpTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if not api_key.strip():
            raise ValueError("DeepSeek API key is empty")
        parsed = urlsplit(endpoint)
        if (
            parsed.scheme != "https"
            or parsed.hostname != "api.deepseek.com"
            or parsed.path != "/chat/completions"
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("DeepSeek endpoint must be the canonical HTTPS chat endpoint")
        if timeout_seconds <= 0:
            raise ValueError("DeepSeek timeout must be positive")
        if not 1 <= max_attempts <= 3:
            raise ValueError("DeepSeek attempts must be between one and three")
        self._api_key = SecretStr(api_key)
        self._endpoint = endpoint
        self._timeout_seconds = timeout_seconds
        self._max_attempts = max_attempts
        self._pricing = pricing or DeepSeekPricing.v4_flash_2026_06_22()
        self._transport = transport or UrllibHttpTransport()
        self._sleep = sleep

    @property
    def pricing(self) -> DeepSeekPricing:
        return self._pricing

    def complete(self, request: ProviderRequest) -> ProviderResponse:
        system_message = (
            "Return exactly one JSON object matching the supplied JSON Schema. "
            "Do not include Markdown or explanatory text. JSON Schema:\n"
            + request.output_schema_json
        )
        payload = _CompletionRequest(
            model=request.model_name,
            messages=(
                _Message(role="system", content=system_message),
                _Message(role="user", content=request.prompt_text),
            ),
            response_format=_ResponseFormat(),
            max_tokens=request.max_output_tokens,
        )
        body = json.dumps(
            payload.model_dump(mode="json"),
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        headers = (
            ("Accept", "application/json"),
            ("Authorization", f"Bearer {self._api_key.get_secret_value()}"),
            ("Content-Type", "application/json"),
            ("User-Agent", "CodeReview-MAS/1.0"),
        )
        started = time.monotonic()
        response: HttpResponse | None = None
        for attempt in range(1, self._max_attempts + 1):
            try:
                response = self._transport.post_json(
                    url=self._endpoint,
                    headers=headers,
                    body=body,
                    timeout_seconds=self._timeout_seconds,
                )
            except DeepSeekTransportError:
                if attempt == self._max_attempts:
                    raise
                self._sleep(0.5 * (2 ** (attempt - 1)))
                continue
            if response.status_code in self._retryable_statuses and attempt < self._max_attempts:
                self._sleep(0.5 * (2 ** (attempt - 1)))
                continue
            break
        if response is None:
            raise DeepSeekTransportError("DeepSeek transport produced no response")
        if response.status_code != 200:
            raise DeepSeekRequestError(
                f"DeepSeek request failed with HTTP status {response.status_code}"
            )
        try:
            parsed_response = _CompletionResponse.model_validate(
                cast(object, json.loads(response.body))
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValidationError) as error:
            raise DeepSeekResponseError(
                "DeepSeek returned an invalid completion envelope"
            ) from error
        content = parsed_response.choices[0].message.content
        if content is None or not content.strip():
            raise DeepSeekResponseError("DeepSeek returned an empty JSON completion")
        usage = parsed_response.usage
        hit_tokens = usage.prompt_cache_hit_tokens or 0
        if usage.prompt_cache_miss_tokens is None:
            miss_tokens = max(0, usage.prompt_tokens - hit_tokens)
        else:
            miss_tokens = usage.prompt_cache_miss_tokens
        cost_numerator = (
            hit_tokens * self._pricing.cache_hit_input_microusd_per_million
            + miss_tokens * self._pricing.cache_miss_input_microusd_per_million
            + usage.completion_tokens * self._pricing.output_microusd_per_million
        )
        cost_microusd = math.ceil(cost_numerator / 1_000_000)
        return ProviderResponse(
            model_name=parsed_response.model,
            output_json=content,
            input_tokens=usage.prompt_tokens,
            output_tokens=usage.completion_tokens,
            cost_microusd=cost_microusd,
            latency_ms=int((time.monotonic() - started) * 1000),
        )
