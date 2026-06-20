"""Generate deterministic synthetic Phase 0 evaluation fixtures."""

import argparse
import json
from pathlib import Path

from evals.models import EvalCase, EvalIssueLabel, Prediction

ROOT = Path(__file__).resolve().parents[1]


def _jsonl(models: tuple[EvalCase | Prediction, ...]) -> str:
    return "".join(
        json.dumps(model.model_dump(mode="json"), sort_keys=True) + "\n" for model in models
    )


def build_cases() -> tuple[EvalCase, ...]:
    cases: list[EvalCase] = []
    for number in range(1, 21):
        case_id = f"case-{number:03d}"
        has_defect = number <= 15
        issues = (
            (
                EvalIssueLabel(
                    issue_id=f"issue-{number:03d}",
                    category="correctness" if number % 3 else "security",
                    severity="medium" if number % 4 else "high",
                    path=f"src/fixture_{number:03d}.py",
                    line=number + 3,
                    introduced=True,
                    evidence_types=("synthetic-test-failure",),
                ),
            )
            if has_defect
            else ()
        )
        cases.append(
            EvalCase(
                case_id=case_id,
                base_commit="a" * 39 + f"{number % 16:x}",
                head_commit="b" * 39 + f"{number % 16:x}",
                change_type="synthetic-bugfix" if has_defect else "synthetic-refactor",
                ground_truth_issues=issues,
                acceptable_patch_behavior=(
                    "Correct the labelled behavior." if has_defect else None
                ),
                fail_to_pass_tests=((f"test_fixture_{number:03d}",) if has_defect else ()),
                pass_to_pass_tests=("test_existing_behavior",),
                no_defect_confirmed_by=("phase0-reviewer" if not has_defect else None),
                annotator="phase0-annotator",
                reviewer="phase0-reviewer",
                source_license="CC0-1.0-synthetic",
                sensitive_data_checked=True,
            )
        )
    return tuple(cases)


def build_expected(cases: tuple[EvalCase, ...]) -> tuple[Prediction, ...]:
    return tuple(
        Prediction(
            case_id=case.case_id,
            published_issue_ids=tuple(issue.issue_id for issue in case.ground_truth_issues),
        )
        for case in cases
    )


def build_fixture_predictions(cases: tuple[EvalCase, ...]) -> tuple[Prediction, ...]:
    predictions: list[Prediction] = []
    for number, case in enumerate(cases, start=1):
        issue_ids: tuple[str, ...]
        if number <= 12:
            issue_ids = (f"issue-{number:03d}",)
        elif number == 13:
            issue_ids = ("fp-013",)
        elif number in (16, 17):
            issue_ids = (f"fp-{number:03d}",)
        else:
            issue_ids = ()
        predictions.append(Prediction(case_id=case.case_id, published_issue_ids=issue_ids))
    return tuple(predictions)


def generate(check: bool) -> list[Path]:
    cases = build_cases()
    expected = build_expected(cases)
    predictions = build_fixture_predictions(cases)
    outputs = (
        (ROOT / "evals" / "datasets" / "phase0-golden-v1.jsonl", _jsonl(cases)),
        (ROOT / "evals" / "expected" / "phase0-expected-v1.jsonl", _jsonl(expected)),
        (
            ROOT / "evals" / "expected" / "phase0-fixture-predictions-v1.jsonl",
            _jsonl(predictions),
        ),
    )
    failures: list[Path] = []
    for path, content in outputs:
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                failures.append(path)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
    return failures


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    failures = generate(args.check)
    for failure in failures:
        print(f"drift: {failure.relative_to(ROOT)}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
