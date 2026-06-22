"""Recomputable per-task cost and explicit backpressure decisions."""

import math
from datetime import date
from enum import StrEnum

from codereview_mas_contracts.base import ShortText, StrictModel
from pydantic import Field, model_validator


class MeasurementSource(StrEnum):
    MEASURED = "measured"
    ASSUMED = "assumed"


class TaskMeasurement(StrictModel):
    source: MeasurementSource
    measured_at: date
    model_input_tokens: int = Field(ge=0)
    model_output_tokens: int = Field(ge=0)
    sandbox_compute_ms: int = Field(ge=0)
    static_compute_ms: int = Field(ge=0)
    scan_compute_ms: int = Field(ge=0)
    storage_byte_hours: int = Field(ge=0)
    telemetry_bytes: int = Field(ge=0)
    egress_bytes: int = Field(ge=0)
    warm_pool_idle_ms: int = Field(ge=0)


class CostInputs(StrictModel):
    price_date: date
    currency: ShortText = "USD"
    input_token_microusd: int = Field(ge=0)
    output_token_microusd: int = Field(ge=0)
    sandbox_ms_microusd: int = Field(ge=0)
    static_ms_microusd: int = Field(ge=0)
    scan_ms_microusd: int = Field(ge=0)
    storage_byte_hour_microusd: int = Field(ge=0)
    telemetry_byte_microusd: int = Field(ge=0)
    egress_byte_microusd: int = Field(ge=0)
    warm_pool_idle_ms_microusd: int = Field(ge=0)


class CostEstimate(StrictModel):
    model_microusd: int = Field(ge=0)
    sandbox_microusd: int = Field(ge=0)
    static_analysis_microusd: int = Field(ge=0)
    scanning_microusd: int = Field(ge=0)
    storage_microusd: int = Field(ge=0)
    telemetry_microusd: int = Field(ge=0)
    egress_microusd: int = Field(ge=0)
    warm_pool_microusd: int = Field(ge=0)
    total_microusd: int = Field(ge=0)
    source: MeasurementSource
    price_date: date

    @model_validator(mode="after")
    def total_matches_components(self) -> CostEstimate:
        components = (
            self.model_microusd
            + self.sandbox_microusd
            + self.static_analysis_microusd
            + self.scanning_microusd
            + self.storage_microusd
            + self.telemetry_microusd
            + self.egress_microusd
            + self.warm_pool_microusd
        )
        if components != self.total_microusd:
            raise ValueError("total cost must equal component costs")
        return self


def estimate_cost(measurement: TaskMeasurement, prices: CostInputs) -> CostEstimate:
    model = (
        measurement.model_input_tokens * prices.input_token_microusd
        + measurement.model_output_tokens * prices.output_token_microusd
    )
    sandbox = measurement.sandbox_compute_ms * prices.sandbox_ms_microusd
    static = measurement.static_compute_ms * prices.static_ms_microusd
    scanning = measurement.scan_compute_ms * prices.scan_ms_microusd
    storage = measurement.storage_byte_hours * prices.storage_byte_hour_microusd
    telemetry = measurement.telemetry_bytes * prices.telemetry_byte_microusd
    egress = measurement.egress_bytes * prices.egress_byte_microusd
    warm = measurement.warm_pool_idle_ms * prices.warm_pool_idle_ms_microusd
    return CostEstimate(
        model_microusd=model,
        sandbox_microusd=sandbox,
        static_analysis_microusd=static,
        scanning_microusd=scanning,
        storage_microusd=storage,
        telemetry_microusd=telemetry,
        egress_microusd=egress,
        warm_pool_microusd=warm,
        total_microusd=model + sandbox + static + scanning + storage + telemetry + egress + warm,
        source=measurement.source,
        price_date=prices.price_date,
    )


def percentile(values: tuple[int, ...], quantile: float) -> int:
    if not values:
        raise ValueError("at least one measurement is required")
    if not 0.0 <= quantile <= 1.0:
        raise ValueError("quantile must be between zero and one")
    ordered = sorted(values)
    return ordered[max(0, math.ceil(quantile * len(ordered)) - 1)]


class AdmissionKind(StrEnum):
    ACCEPT = "accept"
    BACKPRESSURE = "backpressure"
    DEGRADE = "degrade"
    REJECT = "reject"


class CapacityLimits(StrictModel):
    tenant_concurrency: int = Field(ge=1)
    system_concurrency: int = Field(ge=1)
    backpressure_queue_depth: int = Field(ge=1)
    reject_queue_depth: int = Field(ge=2)
    max_task_cost_microusd: int = Field(ge=0)

    @model_validator(mode="after")
    def thresholds_are_ordered(self) -> CapacityLimits:
        if self.reject_queue_depth <= self.backpressure_queue_depth:
            raise ValueError("reject queue depth must exceed backpressure depth")
        if self.tenant_concurrency > self.system_concurrency:
            raise ValueError("tenant concurrency cannot exceed system concurrency")
        return self


class AdmissionDecision(StrictModel):
    decision: AdmissionKind
    reason: ShortText


def evaluate_admission(
    *,
    limits: CapacityLimits,
    tenant_running: int,
    system_running: int,
    queue_depth: int,
    estimated_cost_microusd: int,
) -> AdmissionDecision:
    if min(tenant_running, system_running, queue_depth, estimated_cost_microusd) < 0:
        raise ValueError("capacity measurements cannot be negative")
    if queue_depth >= limits.reject_queue_depth:
        return AdmissionDecision(decision=AdmissionKind.REJECT, reason="queue rejection threshold")
    if estimated_cost_microusd > limits.max_task_cost_microusd:
        return AdmissionDecision(decision=AdmissionKind.REJECT, reason="task cost budget")
    if system_running >= limits.system_concurrency:
        return AdmissionDecision(decision=AdmissionKind.BACKPRESSURE, reason="system concurrency")
    if tenant_running >= limits.tenant_concurrency:
        return AdmissionDecision(decision=AdmissionKind.BACKPRESSURE, reason="tenant concurrency")
    if queue_depth >= limits.backpressure_queue_depth:
        return AdmissionDecision(
            decision=AdmissionKind.DEGRADE, reason="queue degradation threshold"
        )
    return AdmissionDecision(decision=AdmissionKind.ACCEPT, reason="within measured limits")
