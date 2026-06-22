"""Budgeted structured model gateway with redacted invocation provenance."""

import hashlib
import json
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from uuid import UUID

from codereview_mas_contracts.base import SemVer, Sha256Digest, ShortText, StrictModel
from codereview_mas_contracts.common import Budget, ModelInvocationRef
from codereview_mas_contracts.ids import ModelInvocationId
from codereview_mas_observability import SpanName, Telemetry
from pydantic import BaseModel, Field, ValidationError

from .prompt_manifest import PromptEntry


class ModelProfile(StrictModel):
    profile_id: ShortText
    provider: ShortText
    model_name: ShortText
    capabilities: tuple[ShortText, ...] = Field(min_length=1, max_length=32)
    max_input_tokens: int = Field(gt=0)
    max_output_tokens: int = Field(gt=0)
    cost_per_input_token_microusd: int = Field(ge=0)
    cost_per_output_token_microusd: int = Field(ge=0)


class ProviderRequest(StrictModel):
    model_name: ShortText
    prompt_text: str = Field(min_length=1, max_length=2_000_000)
    input_json: str = Field(max_length=2_000_000)
    output_schema_json: str = Field(min_length=2, max_length=1_000_000)
    max_output_tokens: int = Field(gt=0)


class ProviderResponse(StrictModel):
    model_name: ShortText
    output_json: str = Field(max_length=2_000_000)
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cost_microusd: int = Field(ge=0)
    latency_ms: int = Field(ge=0)


class ModelProvider(Protocol):
    def complete(self, request: ProviderRequest) -> ProviderResponse: ...


class StaticFakeProvider:
    """Offline provider returning a caller-supplied structured fixture."""

    def __init__(self, output: BaseModel, *, model_name: str = "fake-structured-reviewer") -> None:
        self._output_json = output.model_dump_json()
        self._model_name = model_name
        self.calls = 0

    def complete(self, request: ProviderRequest) -> ProviderResponse:
        self.calls += 1
        return ProviderResponse(
            model_name=self._model_name,
            output_json=self._output_json,
            input_tokens=max(1, len(request.input_json.encode("utf-8")) // 4),
            output_tokens=max(1, len(self._output_json.encode("utf-8")) // 4),
            cost_microusd=0,
            latency_ms=0,
        )


class ModelBudgetExceededError(RuntimeError):
    pass


class StructuredOutputError(RuntimeError):
    pass


class InvocationMetadata(StrictModel):
    invocation: ModelInvocationRef
    provider: ShortText
    input_hash: Sha256Digest
    output_hash: Sha256Digest
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    cost_microusd: int = Field(ge=0)
    latency_ms: int = Field(ge=0)
    prompt_template_hash: Sha256Digest
    gateway_version: SemVer


@dataclass(frozen=True)
class InvocationResult[OutputT: BaseModel]:
    output: OutputT
    metadata: InvocationMetadata


class ModelGateway:
    def __init__(
        self,
        *,
        profiles: Mapping[str, ModelProfile],
        provider: ModelProvider,
        repository_root: Path,
        telemetry: Telemetry | None = None,
    ) -> None:
        self._profiles = dict(profiles)
        self._provider = provider
        self._root = repository_root.resolve()
        self._telemetry = telemetry

    def invoke_structured[OutputT: BaseModel](
        self,
        *,
        profile_id: str,
        prompt: PromptEntry,
        input_value: BaseModel,
        output_model: type[OutputT],
        budget: Budget,
    ) -> InvocationResult[OutputT]:
        profile = self._profiles.get(profile_id)
        if profile is None:
            raise ValueError(f"unknown model profile: {profile_id}")
        if profile_id not in prompt.compatible_model_profiles:
            raise ValueError("model profile is not compatible with Prompt version")
        template_path = (self._root / prompt.template).resolve()
        if not template_path.is_relative_to(self._root) or not template_path.is_file():
            raise ValueError("Prompt template is outside the repository or missing")
        template = template_path.read_text(encoding="utf-8")
        input_json = input_value.model_dump_json()
        estimated_input_tokens = max(1, len(input_json.encode("utf-8")) // 4)
        if estimated_input_tokens > profile.max_input_tokens:
            raise ModelBudgetExceededError("model profile input token limit exceeded")
        if estimated_input_tokens + profile.max_output_tokens > budget.max_model_tokens:
            raise ModelBudgetExceededError("task model token budget exceeded")
        if budget.max_cost_microusd <= 0 and (
            profile.cost_per_input_token_microusd > 0 or profile.cost_per_output_token_microusd > 0
        ):
            raise ModelBudgetExceededError("task model cost budget is zero")

        rendered = template.replace("{{ context_pack_json }}", input_json)
        output_schema_json = json.dumps(
            output_model.model_json_schema(mode="validation"),
            sort_keys=True,
            separators=(",", ":"),
        )
        request = ProviderRequest(
            model_name=profile.model_name,
            prompt_text=rendered,
            input_json=input_json,
            output_schema_json=output_schema_json,
            max_output_tokens=min(profile.max_output_tokens, budget.max_model_tokens),
        )
        started = time.monotonic()
        if self._telemetry is None:
            response = self._provider.complete(request)
        else:
            with self._telemetry.span(
                SpanName.MODEL,
                attributes={
                    "model.provider": profile.provider,
                    "model.name": profile.model_name,
                    "prompt.id": prompt.prompt_id,
                    "prompt.version": prompt.version,
                },
            ) as span:
                response = self._provider.complete(request)
                span.set_attribute("model.input_tokens", response.input_tokens)
                span.set_attribute("model.output_tokens", response.output_tokens)
                span.set_attribute("cost.microusd", response.cost_microusd)
                span.set_attribute("duration.ms", response.latency_ms)
        elapsed_ms = int((time.monotonic() - started) * 1000)
        if response.input_tokens + response.output_tokens > budget.max_model_tokens:
            raise ModelBudgetExceededError("provider response exceeded task token budget")
        if response.cost_microusd > budget.max_cost_microusd:
            raise ModelBudgetExceededError("provider response exceeded task cost budget")
        try:
            output = output_model.model_validate_json(response.output_json)
        except ValidationError as error:
            raise StructuredOutputError("provider output failed the declared Schema") from error

        input_hash = _digest(input_json.encode("utf-8"))
        output_hash = _digest(response.output_json.encode("utf-8"))
        invocation_seed = (
            f"{profile_id}:{prompt.prompt_id}:{prompt.version}:{input_hash}:{output_hash}"
        )
        metadata = InvocationMetadata(
            invocation=ModelInvocationRef(
                invocation_id=_stable_invocation_id(invocation_seed),
                model_profile=profile_id,
                model_name=response.model_name,
                prompt_id=prompt.prompt_id,
                prompt_version=prompt.version,
            ),
            provider=profile.provider,
            input_hash=input_hash,
            output_hash=output_hash,
            input_tokens=response.input_tokens,
            output_tokens=response.output_tokens,
            cost_microusd=response.cost_microusd,
            latency_ms=max(response.latency_ms, elapsed_ms),
            prompt_template_hash=prompt.template_hash,
            gateway_version="1.0.0",
        )
        return InvocationResult(output=output, metadata=metadata)


def _digest(content: bytes) -> str:
    return "sha256:" + hashlib.sha256(content).hexdigest()


def _stable_invocation_id(value: str) -> ModelInvocationId:
    raw = hashlib.sha256(value.encode("utf-8")).digest()[:16]
    return ModelInvocationId(UUID(bytes=raw, version=4))
