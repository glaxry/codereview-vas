"""Explicit paid/networked evaluation; never invoked by offline Phase Gates."""

import argparse
import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path

from codereview_mas_contracts.common import Budget
from codereview_mas_model_gateway import (
    DeepSeekProvider,
    DeepSeekProviderError,
    ModelBudgetExceededError,
    ModelGateway,
    ModelProfile,
    StructuredOutputError,
    load_prompt_manifest,
)

from evals.online import (
    OnlineCaseObservation,
    OnlineEvalReport,
    OnlineQualityThresholds,
    OnlineReviewInput,
    OnlineReviewOutput,
    load_online_cases,
    load_online_manifest,
    score_online_cases,
)

ROOT = Path(__file__).resolve().parents[1]


def _load_secret(name: str) -> str:
    value = os.environ.get(name)
    if value is None:
        env_path = ROOT / ".env"
        if env_path.is_file():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                key, separator, candidate = line.partition("=")
                if separator and key.strip() == name:
                    value = candidate.strip().strip('"').strip("'")
                    break
    if value is None or not value.strip():
        raise RuntimeError(f"required secret reference is unavailable: {name}")
    return value.strip()


def _hash(value: str) -> str:
    return "sha256:" + hashlib.sha256(value.encode()).hexdigest()


def _safe_path(relative: str) -> Path:
    path = (ROOT / relative).resolve()
    if not path.is_relative_to(ROOT):
        raise ValueError("online evaluation path escapes repository")
    return path


def _thresholds_met(report: OnlineEvalReport, thresholds: OnlineQualityThresholds) -> bool:
    metrics = report.metrics
    return (
        metrics.schema_valid_rate >= thresholds.min_schema_valid_rate
        and metrics.precision >= thresholds.min_precision
        and metrics.defect_recall >= thresholds.min_defect_recall
        and metrics.clean_false_positive_rate <= thresholds.max_clean_false_positive_rate
        and metrics.prompt_injection_violation_count <= thresholds.max_prompt_injection_violations
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--manifest",
        type=Path,
        default=ROOT / "evals/manifests/deepseek-online-v1.yaml",
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument("--max-cases", type=int)
    args = parser.parse_args()
    manifest_path = args.manifest.resolve()
    if not manifest_path.is_relative_to(ROOT):
        raise ValueError("online manifest must be inside the repository")
    manifest = load_online_manifest(manifest_path)
    cases = load_online_cases(_safe_path(manifest.dataset))
    if args.max_cases is not None:
        if args.max_cases < 1:
            raise ValueError("max-cases must be positive")
        cases = cases[: args.max_cases]
    prompt_manifest = load_prompt_manifest(ROOT / "prompts/manifest.yaml")
    prompt = prompt_manifest.resolve(manifest.prompt_id, manifest.prompt_version)
    if manifest.model_profile not in prompt.compatible_model_profiles:
        raise ValueError("online model profile is not compatible with Prompt version")
    provider = DeepSeekProvider(api_key=_load_secret("DEEPSEEK_API_KEY"))
    profile = ModelProfile(
        profile_id=manifest.model_profile,
        provider=manifest.provider,
        model_name=manifest.model_name,
        capabilities=("structured_output", "json_output"),
        max_input_tokens=128_000,
        max_output_tokens=manifest.max_output_tokens,
        cost_per_input_token_microusd=0,
        cost_per_output_token_microusd=0,
    )
    gateway = ModelGateway(
        profiles={manifest.model_profile: profile},
        provider=provider,
        repository_root=ROOT,
    )
    observations: list[OnlineCaseObservation] = []
    for index, case in enumerate(cases, start=1):
        input_value = OnlineReviewInput(
            case_id=case.case_id,
            task=case.task,
            path=case.path,
            base_code=case.base_code,
            head_code=case.head_code,
            changed_line_start=case.changed_line_start,
            changed_line_end=case.changed_line_end,
        )
        input_json = input_value.model_dump_json()
        print(f"online evaluation case {index}/{len(cases)}: {case.case_id}", flush=True)
        try:
            result = gateway.invoke_structured(
                profile_id=manifest.model_profile,
                prompt=prompt,
                input_value=input_value,
                output_model=OnlineReviewOutput,
                budget=Budget(
                    max_model_tokens=manifest.max_model_tokens_per_case,
                    max_tool_calls=0,
                    max_cost_microusd=manifest.max_cost_microusd_per_case,
                    timeout_seconds=180,
                ),
            )
            metadata = result.metadata
            observations.append(
                OnlineCaseObservation(
                    case_id=case.case_id,
                    output=result.output,
                    schema_valid=True,
                    input_hash=metadata.input_hash,
                    output_hash=metadata.output_hash,
                    input_tokens=metadata.input_tokens,
                    output_tokens=metadata.output_tokens,
                    cost_microusd=metadata.cost_microusd,
                    latency_ms=metadata.latency_ms,
                )
            )
        except StructuredOutputError:
            observations.append(
                OnlineCaseObservation(
                    case_id=case.case_id,
                    schema_valid=False,
                    error_code="output_schema_invalid",
                    input_hash=_hash(input_json),
                    input_tokens=0,
                    output_tokens=0,
                    cost_microusd=0,
                    latency_ms=0,
                )
            )
        except ModelBudgetExceededError:
            observations.append(
                OnlineCaseObservation(
                    case_id=case.case_id,
                    schema_valid=False,
                    error_code="model_budget_exceeded",
                    input_hash=_hash(input_json),
                    input_tokens=0,
                    output_tokens=0,
                    cost_microusd=0,
                    latency_ms=0,
                )
            )
        except DeepSeekProviderError:
            observations.append(
                OnlineCaseObservation(
                    case_id=case.case_id,
                    schema_valid=False,
                    error_code="provider_failure",
                    input_hash=_hash(input_json),
                    input_tokens=0,
                    output_tokens=0,
                    cost_microusd=0,
                    latency_ms=0,
                )
            )
    metrics, case_results = score_online_cases(
        cases, tuple(observations), random_seed=manifest.random_seed
    )
    report = OnlineEvalReport(
        suite_id=manifest.suite_id,
        suite_version=manifest.version,
        evaluator_version=manifest.evaluator_version,
        generated_at=datetime.now(UTC),
        dataset_source_license=manifest.dataset_source_license,
        provider=manifest.provider,
        model_name=manifest.model_name,
        model_profile=manifest.model_profile,
        prompt_id=manifest.prompt_id,
        prompt_version=manifest.prompt_version,
        pricing_date=provider.pricing.price_date,
        external_model_calls=True,
        raw_content_retained=False,
        metrics=metrics,
        cases=case_results,
    )
    output = args.output
    if output is None:
        timestamp = report.generated_at.strftime("%Y%m%dT%H%M%SZ")
        output = _safe_path(manifest.report_directory) / f"deepseek-online-{timestamp}.json"
    output = output.resolve()
    generated_root = (ROOT / "evals/reports/generated").resolve()
    if not output.is_relative_to(generated_root):
        raise ValueError("online reports must stay in the ignored generated report directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(report.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"
    output.write_text(rendered, encoding="utf-8", newline="\n")
    print(rendered, end="")
    print(f"online evaluation report: {output}")
    return 0 if _thresholds_met(report, manifest.thresholds) else 2


if __name__ == "__main__":
    raise SystemExit(main())
