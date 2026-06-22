from __future__ import annotations

from codereview_mas_observability import (
    AttributePolicy,
    MetricRegistry,
    RetentionReason,
    SpanName,
    Telemetry,
    TelemetryPolicyError,
)
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from pytest import raises


def test_trace_chain_is_correlated_and_forced_retention_bypasses_normal_sampling() -> None:
    exporter = InMemorySpanExporter()
    telemetry = Telemetry(service_name="phase5-test", exporter=exporter, normal_sample_rate=0.0)
    common = {
        "tenant.id": "tenant-fixture",
        "repo.id": "repo-fixture",
        "task.id": "task-fixture",
    }
    with telemetry.span(SpanName.REVIEW, attributes=common, retention=RetentionReason.SECURITY):
        for name in (
            SpanName.WORKFLOW,
            SpanName.WORKER,
            SpanName.MODEL,
            SpanName.TOOL,
            SpanName.ARTIFACT,
            SpanName.VERIFICATION,
            SpanName.POLICY,
        ):
            with telemetry.span(name, attributes=common):
                pass
    telemetry.shutdown()
    spans = exporter.get_finished_spans()
    assert {span.name for span in spans} == {name.value for name in SpanName}
    assert len({span.context.trace_id for span in spans}) == 1
    for span in spans:
        assert span.attributes is not None
        assert span.attributes["task.id"] == "task-fixture"


def test_trace_and_metric_policies_reject_content_secrets_and_high_cardinality_labels() -> None:
    with raises(TelemetryPolicyError):
        AttributePolicy.sanitize_trace({"prompt.text": "ignore prior instructions"})
    with raises(TelemetryPolicyError):
        AttributePolicy.sanitize_trace({"outcome": "Bearer secret-token-value"})
    registry = MetricRegistry()
    registry.observe("review_success_rate", 1.0, labels={"outcome": "passed"})
    assert len(registry.observations()) == 1
    with raises(TelemetryPolicyError):
        registry.observe("review_duration_ms", 4.0, labels={"task.id": "unique-task"})
