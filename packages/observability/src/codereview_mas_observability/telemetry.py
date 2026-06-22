"""OpenTelemetry integration with strict redaction and cardinality controls."""

import hashlib
import re
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from enum import StrEnum

from opentelemetry.context import Context
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter
from opentelemetry.sdk.trace.sampling import Decision, Sampler, SamplingResult
from opentelemetry.trace import (
    Link,
    Span,
    SpanKind,
    Status,
    StatusCode,
    TraceState,
    get_current_span,
)
from opentelemetry.util.types import Attributes


class TelemetryPolicyError(ValueError):
    pass


class SpanName(StrEnum):
    REVIEW = "review.task"
    WORKFLOW = "workflow.run"
    WORKER = "worker.run"
    MODEL = "model.invoke"
    TOOL = "tool.invoke"
    ARTIFACT = "artifact.persist"
    VERIFICATION = "verification.run"
    POLICY = "policy.evaluate"


class RetentionReason(StrEnum):
    NORMAL = "sampled"
    FAILURE = "failure"
    SECURITY = "security"
    HIGH_COST = "high_cost"


TraceScalar = str | bool | int | float
_forced_retention: ContextVar[RetentionReason | None] = ContextVar(
    "codereview_forced_retention", default=None
)


class AttributePolicy:
    """Allow only documented non-content trace fields and bounded metric labels."""

    trace_keys = frozenset(
        {
            "tenant.id",
            "repo.id",
            "task.id",
            "base.sha",
            "head.sha",
            "workflow.version",
            "policy.version",
            "worker.name",
            "strategy.id",
            "model.provider",
            "model.name",
            "prompt.id",
            "prompt.version",
            "model.input_tokens",
            "model.output_tokens",
            "model.cached_tokens",
            "cost.microusd",
            "duration.ms",
            "tool.name",
            "tool.version",
            "sandbox.image_digest",
            "artifact.hash",
            "retry.reason",
            "outcome",
            "security.finding",
            "codereview.retention",
        }
    )
    metric_label_keys = frozenset(
        {"worker.name", "strategy.id", "outcome", "severity", "phase", "check.kind"}
    )
    _forbidden_key = re.compile(
        r"(?:^|\.)(?:source|code|prompt\.text|secret|token_value|password|authorization|pii)(?:\.|$)",
        re.IGNORECASE,
    )
    _secret_value = re.compile(
        r"(?:sk-[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9]{12,}|Bearer\s+[A-Za-z0-9._-]+)",
        re.IGNORECASE,
    )

    @classmethod
    def sanitize_trace(cls, attributes: Mapping[str, TraceScalar]) -> dict[str, TraceScalar]:
        clean: dict[str, TraceScalar] = {}
        for key, value in attributes.items():
            if key not in cls.trace_keys or cls._forbidden_key.search(key):
                raise TelemetryPolicyError(f"trace attribute is not allowed: {key}")
            if isinstance(value, str):
                if len(value) > 256:
                    raise TelemetryPolicyError(f"trace attribute is too long: {key}")
                if cls._secret_value.search(value):
                    raise TelemetryPolicyError(f"trace attribute contains secret-like data: {key}")
            clean[key] = value
        return clean

    @classmethod
    def sanitize_metric_labels(cls, labels: Mapping[str, str]) -> tuple[tuple[str, str], ...]:
        clean: list[tuple[str, str]] = []
        for key, value in labels.items():
            if key not in cls.metric_label_keys:
                raise TelemetryPolicyError(f"metric label is high-cardinality or unknown: {key}")
            if not value or len(value) > 64 or cls._secret_value.search(value):
                raise TelemetryPolicyError(f"metric label is unsafe: {key}")
            clean.append((key, value))
        return tuple(sorted(clean))


class ReadinessSampler(Sampler):
    """Deterministically sample normal tasks and retain critical task classes."""

    def __init__(self, normal_rate: float = 0.10) -> None:
        if not 0.0 <= normal_rate <= 1.0:
            raise ValueError("normal sampling rate must be between zero and one")
        self._normal_rate = normal_rate

    def should_sample(
        self,
        parent_context: Context | None,
        trace_id: int,
        name: str,
        kind: SpanKind | None = None,
        attributes: Attributes = None,
        links: Sequence[Link] | None = None,
        trace_state: TraceState | None = None,
    ) -> SamplingResult:
        del name, kind, links
        values = attributes or {}
        if (
            parent_context is not None
            and get_current_span(parent_context).get_span_context().trace_flags.sampled
        ):
            return SamplingResult(
                Decision.RECORD_AND_SAMPLE, attributes=attributes, trace_state=trace_state
            )
        retention = values.get("codereview.retention")
        if retention in {
            RetentionReason.FAILURE.value,
            RetentionReason.SECURITY.value,
            RetentionReason.HIGH_COST.value,
        }:
            return SamplingResult(
                Decision.RECORD_AND_SAMPLE, attributes=attributes, trace_state=trace_state
            )
        bucket = int(hashlib.sha256(trace_id.to_bytes(16, "big")).hexdigest()[:8], 16)
        decision = (
            Decision.RECORD_AND_SAMPLE
            if bucket / 0xFFFFFFFF <= self._normal_rate
            else Decision.DROP
        )
        return SamplingResult(decision, attributes=attributes, trace_state=trace_state)

    def get_description(self) -> str:
        return f"ReadinessSampler(normal_rate={self._normal_rate:.4f})"


class Telemetry:
    """Local-safe OTel provider; exporters are supplied explicitly by the caller."""

    def __init__(
        self,
        *,
        service_name: str,
        exporter: SpanExporter | None = None,
        normal_sample_rate: float = 1.0,
    ) -> None:
        provider = TracerProvider(
            resource=Resource.create({"service.name": service_name}),
            sampler=ReadinessSampler(normal_sample_rate),
        )
        if exporter is not None:
            provider.add_span_processor(SimpleSpanProcessor(exporter))
        self._provider = provider
        self._tracer = provider.get_tracer("codereview-mas", "1.0.0")

    @contextmanager
    def span(
        self,
        name: SpanName,
        *,
        attributes: Mapping[str, TraceScalar],
        retention: RetentionReason = RetentionReason.NORMAL,
    ) -> Iterator[Span]:
        values = dict(attributes)
        inherited = _forced_retention.get()
        effective = inherited or retention
        values["codereview.retention"] = effective.value
        clean = AttributePolicy.sanitize_trace(values)
        token = _forced_retention.set(
            effective if effective is not RetentionReason.NORMAL else None
        )
        try:
            with self._tracer.start_as_current_span(name.value, attributes=clean) as span:
                try:
                    yield span
                except Exception as error:
                    span.record_exception(error, attributes={"exception.escaped": True})
                    span.set_status(Status(StatusCode.ERROR))
                    raise
                else:
                    span.set_status(Status(StatusCode.OK))
        finally:
            _forced_retention.reset(token)

    def shutdown(self) -> None:
        self._provider.shutdown()


@dataclass(frozen=True)
class MetricObservation:
    name: str
    value: float
    labels: tuple[tuple[str, str], ...]


class MetricRegistry:
    """Bounded metric facade used by dashboards and capacity fixtures."""

    _allowed_names = frozenset(
        {
            "review_success_rate",
            "review_duration_ms",
            "queue_lag_ms",
            "projection_lag_ms",
            "worker_heartbeat_age_ms",
            "dlq_depth",
            "sandbox_cold_start_ms",
            "actionable_issue_precision",
            "human_override_rate",
            "task_cost_microusd",
        }
    )

    def __init__(self) -> None:
        self._observations: list[MetricObservation] = []

    def observe(self, name: str, value: float, *, labels: Mapping[str, str]) -> None:
        if name not in self._allowed_names:
            raise TelemetryPolicyError(f"metric is not registered: {name}")
        self._observations.append(
            MetricObservation(
                name=name,
                value=value,
                labels=AttributePolicy.sanitize_metric_labels(labels),
            )
        )

    def observations(self) -> tuple[MetricObservation, ...]:
        return tuple(self._observations)
