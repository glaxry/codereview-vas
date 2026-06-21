"""Deterministic Phase 4 memory and incremental-index evaluation."""

import json
from enum import StrEnum
from pathlib import Path
from typing import Annotated

import yaml
from codereview_mas_contracts.base import SemVer, ShortText, StrictModel
from pydantic import Field, StringConstraints


class Phase4EvalCategory(StrEnum):
    MEMORY_HIT = "memory_hit"
    STALE_INJECTION = "stale_injection"
    CONFLICT_DETECTION = "conflict_detection"
    INCREMENTAL_REBUILD = "incremental_rebuild"
    SYMBOL_RECALL = "symbol_recall"
    INDEX_COST = "index_cost"


Phase4CaseId = Annotated[str, StringConstraints(pattern=r"^phase4-case-[0-9]{3}$")]


class Phase4EvalCase(StrictModel):
    case_id: Phase4CaseId
    category: Phase4EvalCategory
    memory_queries: int = Field(ge=0)
    verified_hits: int = Field(ge=0)
    stale_injections: int = Field(ge=0)
    conflicts_present: int = Field(ge=0)
    conflicts_detected: int = Field(ge=0)
    conflicts_silently_selected: int = Field(ge=0)
    files_total: int = Field(ge=0)
    files_rebuilt: int = Field(ge=0)
    old_index_files_rebuilt: int = Field(ge=0)
    expected_symbols: int = Field(ge=0)
    recalled_symbols_at_k: int = Field(ge=0)
    index_time_ms: int = Field(ge=0)
    old_index_time_ms: int = Field(ge=0)
    index_size_bytes: int = Field(ge=0)


class Phase4EvalManifest(StrictModel):
    suite_id: ShortText
    version: SemVer
    dataset: ShortText
    baseline_report: ShortText
    evaluator_version: SemVer
    dataset_source_license: ShortText
    random_seed: int = Field(ge=0)
    parser_version: ShortText
    indexer_version: SemVer
    memory_policy_version: SemVer
    top_k: int = Field(ge=1, le=100)


class Phase4EvalReport(StrictModel):
    suite_id: ShortText
    suite_version: SemVer
    evaluator_version: SemVer
    dataset_source_license: ShortText
    random_seed: int
    sample_count: int = Field(ge=6)
    memory_hit_rate: float = Field(ge=0.0, le=1.0)
    stale_injection_rate: float = Field(ge=0.0, le=1.0)
    conflict_detection_rate: float = Field(ge=0.0, le=1.0)
    conflict_silent_selection_count: int = Field(ge=0)
    incremental_rebuild_ratio: float = Field(ge=0.0, le=1.0)
    old_index_rebuild_ratio: float = Field(ge=0.0, le=1.0)
    symbol_recall_at_k: float = Field(ge=0.0, le=1.0)
    index_time_ms: int = Field(ge=0)
    old_index_time_ms: int = Field(ge=0)
    index_size_bytes: int = Field(ge=0)
    parser_version: ShortText
    indexer_version: SemVer
    memory_policy_version: SemVer
    top_k: int = Field(ge=1, le=100)


def build_phase4_report(
    root: Path, manifest_path: Path
) -> tuple[Phase4EvalManifest, Phase4EvalReport]:
    manifest = Phase4EvalManifest.model_validate(
        yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    )
    cases = tuple(
        Phase4EvalCase.model_validate(json.loads(line))
        for line in (root / manifest.dataset).read_text(encoding="utf-8").splitlines()
        if line.strip()
    )
    if len({case.case_id for case in cases}) != len(cases):
        raise ValueError("Phase 4 evaluation case IDs must be unique")
    if {case.category for case in cases} != set(Phase4EvalCategory):
        raise ValueError("Phase 4 evaluation requires every memory/index category")
    memory_queries = sum(case.memory_queries for case in cases)
    verified_hits = sum(case.verified_hits for case in cases)
    stale_injections = sum(case.stale_injections for case in cases)
    conflicts = sum(case.conflicts_present for case in cases)
    conflicts_detected = sum(case.conflicts_detected for case in cases)
    silent = sum(case.conflicts_silently_selected for case in cases)
    files = sum(case.files_total for case in cases)
    rebuilt = sum(case.files_rebuilt for case in cases)
    old_rebuilt = sum(case.old_index_files_rebuilt for case in cases)
    expected_symbols = sum(case.expected_symbols for case in cases)
    recalled_symbols = sum(case.recalled_symbols_at_k for case in cases)
    report = Phase4EvalReport(
        suite_id=manifest.suite_id,
        suite_version=manifest.version,
        evaluator_version=manifest.evaluator_version,
        dataset_source_license=manifest.dataset_source_license,
        random_seed=manifest.random_seed,
        sample_count=len(cases),
        memory_hit_rate=verified_hits / memory_queries if memory_queries else 1.0,
        stale_injection_rate=stale_injections / memory_queries if memory_queries else 0.0,
        conflict_detection_rate=conflicts_detected / conflicts if conflicts else 1.0,
        conflict_silent_selection_count=silent,
        incremental_rebuild_ratio=rebuilt / files if files else 0.0,
        old_index_rebuild_ratio=old_rebuilt / files if files else 0.0,
        symbol_recall_at_k=(recalled_symbols / expected_symbols if expected_symbols else 1.0),
        index_time_ms=sum(case.index_time_ms for case in cases),
        old_index_time_ms=sum(case.old_index_time_ms for case in cases),
        index_size_bytes=sum(case.index_size_bytes for case in cases),
        parser_version=manifest.parser_version,
        indexer_version=manifest.indexer_version,
        memory_policy_version=manifest.memory_policy_version,
        top_k=manifest.top_k,
    )
    if report.stale_injection_rate != 0.0 or report.conflict_silent_selection_count != 0:
        raise ValueError("Phase 4 has zero tolerance for stale or silently selected conflicts")
    return manifest, report
