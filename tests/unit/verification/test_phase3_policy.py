from pathlib import Path

from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_contracts import CheckStatus, VerificationDecision, VerificationFailureKind
from codereview_mas_contracts.domain import VerificationResult
from codereview_mas_verification.deep_checks import (
    FlakyClassification,
    FlakyResult,
    MutationResult,
)
from codereview_mas_verification.phase3 import (
    NamedFlakyResult,
    Phase3Evidence,
    Phase3PolicyGate,
)
from codereview_mas_verification.security import (
    SbomDocument,
    SecurityFinding,
    SecuritySeverity,
)


def _verification() -> VerificationResult:
    return VerificationResult.model_validate_json(
        Path("packages/contracts/examples/verification-result.full-valid.json").read_text(
            encoding="utf-8"
        )
    )


def _evidence(**changes: object) -> Phase3Evidence:
    values: dict[str, object] = {
        "sbom": SbomDocument(format="SPDX-2.3", files=()),
        "mutation": MutationResult(
            generated=2,
            killed=2,
            survived=0,
            score=1.0,
            budget_exhausted=False,
        ),
    }
    values.update(changes)
    return Phase3Evidence.model_validate(values)


def test_security_finding_is_policy_denied_not_test_failure(tmp_path: Path) -> None:
    gate = Phase3PolicyGate(LocalArtifactStore(tmp_path / "artifacts"))
    finding = SecurityFinding(
        rule_id="secret.fixture",
        severity=SecuritySeverity.CRITICAL,
        path="src/module.py",
        summary="redacted credential finding",
    )

    result = gate.evaluate(_verification(), _evidence(secrets=(finding,)))

    assert result.decision is VerificationDecision.FAIL
    assert result.failure_kind is VerificationFailureKind.SECURITY
    assert result.hard_gate_passed is False


def test_mutation_budget_exhaustion_is_inconclusive(tmp_path: Path) -> None:
    gate = Phase3PolicyGate(LocalArtifactStore(tmp_path / "artifacts"))
    mutation = MutationResult(
        generated=1,
        killed=1,
        survived=0,
        score=1.0,
        budget_exhausted=True,
    )

    result = gate.evaluate(_verification(), _evidence(mutation=mutation))

    assert result.decision is VerificationDecision.INCONCLUSIVE
    assert result.failure_kind is VerificationFailureKind.BUDGET


def test_suspected_flaky_requires_human_review_and_is_recorded(tmp_path: Path) -> None:
    gate = Phase3PolicyGate(LocalArtifactStore(tmp_path / "artifacts"))
    flaky = NamedFlakyResult(
        test_id="tests/test_flaky.py::test_fixture",
        result=FlakyResult(
            classification=FlakyClassification.SUSPECTED_FLAKY,
            attempts=(CheckStatus.FAILED, CheckStatus.PASSED, CheckStatus.FAILED),
        ),
    )

    result = gate.evaluate(_verification(), _evidence(flaky=(flaky,)))

    assert result.decision is VerificationDecision.HUMAN_REVIEW
    assert result.failure_kind is VerificationFailureKind.FLAKY
    assert result.flaky_tests == ("tests/test_flaky.py::test_fixture",)


def test_historical_flaky_failure_cannot_become_patch_failure(tmp_path: Path) -> None:
    gate = Phase3PolicyGate(LocalArtifactStore(tmp_path / "artifacts"))
    flaky = NamedFlakyResult(
        test_id="tests/test_history.py::test_known_flaky",
        historically_flaky=True,
        result=FlakyResult(
            classification=FlakyClassification.STABLE_FAIL,
            attempts=(CheckStatus.FAILED, CheckStatus.FAILED, CheckStatus.FAILED),
        ),
    )

    result = gate.evaluate(_verification(), _evidence(flaky=(flaky,)))

    assert result.decision is VerificationDecision.HUMAN_REVIEW
    assert result.failure_kind is VerificationFailureKind.FLAKY


def test_phase3_gate_is_deterministic_and_preserves_environment_digest(tmp_path: Path) -> None:
    gate = Phase3PolicyGate(LocalArtifactStore(tmp_path / "artifacts"))
    verification = _verification()
    evidence = _evidence()

    first = gate.evaluate(verification, evidence)
    second = gate.evaluate(verification, evidence)

    assert first == second
    assert first.decision is VerificationDecision.PASS
    assert first.sandbox_image_digest == verification.sandbox_image_digest
