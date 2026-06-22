from datetime import date

from codereview_mas_capacity import (
    AdmissionKind,
    CapacityLimits,
    CostInputs,
    MeasurementSource,
    TaskMeasurement,
    estimate_cost,
    evaluate_admission,
    percentile,
)


def _measurement() -> TaskMeasurement:
    return TaskMeasurement(
        source=MeasurementSource.MEASURED,
        measured_at=date(2026, 6, 21),
        model_input_tokens=100,
        model_output_tokens=20,
        sandbox_compute_ms=50,
        static_compute_ms=10,
        scan_compute_ms=5,
        storage_byte_hours=4,
        telemetry_bytes=3,
        egress_bytes=2,
        warm_pool_idle_ms=1,
    )


def test_cost_is_hand_recomputable_and_percentiles_use_nearest_rank() -> None:
    prices = CostInputs(
        price_date=date(2026, 6, 21),
        input_token_microusd=2,
        output_token_microusd=4,
        sandbox_ms_microusd=3,
        static_ms_microusd=2,
        scan_ms_microusd=2,
        storage_byte_hour_microusd=1,
        telemetry_byte_microusd=1,
        egress_byte_microusd=1,
        warm_pool_idle_ms_microusd=1,
    )
    estimate = estimate_cost(_measurement(), prices)
    assert estimate.total_microusd == 470
    assert percentile((1, 2, 3, 4, 5), 0.50) == 3
    assert percentile((1, 2, 3, 4, 5), 0.95) == 5


def test_backpressure_degrade_and_reject_thresholds_are_explicit() -> None:
    limits = CapacityLimits(
        tenant_concurrency=2,
        system_concurrency=4,
        backpressure_queue_depth=5,
        reject_queue_depth=10,
        max_task_cost_microusd=1_000,
    )
    assert (
        evaluate_admission(
            limits=limits,
            tenant_running=0,
            system_running=0,
            queue_depth=0,
            estimated_cost_microusd=100,
        ).decision
        is AdmissionKind.ACCEPT
    )
    assert (
        evaluate_admission(
            limits=limits,
            tenant_running=2,
            system_running=2,
            queue_depth=0,
            estimated_cost_microusd=100,
        ).decision
        is AdmissionKind.BACKPRESSURE
    )
    assert (
        evaluate_admission(
            limits=limits,
            tenant_running=0,
            system_running=0,
            queue_depth=5,
            estimated_cost_microusd=100,
        ).decision
        is AdmissionKind.DEGRADE
    )
    assert (
        evaluate_admission(
            limits=limits,
            tenant_running=0,
            system_running=0,
            queue_depth=10,
            estimated_cost_microusd=100,
        ).decision
        is AdmissionKind.REJECT
    )
