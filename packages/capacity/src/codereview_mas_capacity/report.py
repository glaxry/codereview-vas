"""Deterministic P50/P95 report generation from versioned workload inputs."""

import json
from pathlib import Path

from codereview_mas_contracts.base import SemVer, ShortText, StrictModel
from pydantic import Field

from .model import (
    CapacityLimits,
    CostEstimate,
    CostInputs,
    TaskMeasurement,
    estimate_cost,
    percentile,
)


class CapacityDataset(StrictModel):
    dataset_version: SemVer
    environment: ShortText
    prices: CostInputs
    limits: CapacityLimits
    measurements: tuple[TaskMeasurement, ...] = Field(min_length=5)


class CapacityReport(StrictModel):
    dataset_version: SemVer
    environment: ShortText
    sample_count: int = Field(ge=5)
    measured_sample_count: int = Field(ge=0)
    assumed_sample_count: int = Field(ge=0)
    p50_cost_microusd: int = Field(ge=0)
    p95_cost_microusd: int = Field(ge=0)
    p50_sandbox_ms: int = Field(ge=0)
    p95_sandbox_ms: int = Field(ge=0)
    estimates: tuple[CostEstimate, ...] = Field(min_length=5)
    limits: CapacityLimits


def build_capacity_report(dataset: CapacityDataset) -> CapacityReport:
    estimates = tuple(estimate_cost(item, dataset.prices) for item in dataset.measurements)
    measured_pairs = tuple(
        (measurement, estimate)
        for measurement, estimate in zip(dataset.measurements, estimates, strict=True)
        if measurement.source.value == "measured"
    )
    if not measured_pairs:
        raise ValueError("capacity percentiles require measured samples")
    costs = tuple(estimate.total_microusd for _, estimate in measured_pairs)
    sandbox = tuple(measurement.sandbox_compute_ms for measurement, _ in measured_pairs)
    measured = len(measured_pairs)
    return CapacityReport(
        dataset_version=dataset.dataset_version,
        environment=dataset.environment,
        sample_count=len(dataset.measurements),
        measured_sample_count=measured,
        assumed_sample_count=len(dataset.measurements) - measured,
        p50_cost_microusd=percentile(costs, 0.50),
        p95_cost_microusd=percentile(costs, 0.95),
        p50_sandbox_ms=percentile(sandbox, 0.50),
        p95_sandbox_ms=percentile(sandbox, 0.95),
        estimates=estimates,
        limits=dataset.limits,
    )


def load_capacity_dataset(path: Path) -> CapacityDataset:
    return CapacityDataset.model_validate_json(path.read_text(encoding="utf-8"))


def render_capacity_report(report: CapacityReport) -> str:
    return json.dumps(report.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"
