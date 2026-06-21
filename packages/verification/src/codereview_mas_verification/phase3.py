"""Phase 3 deterministic policy overlay for tool-produced verification facts."""

from __future__ import annotations

import hashlib
from enum import StrEnum
from uuid import UUID

from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_contracts import (
    ArtifactKind,
    CheckKind,
    CheckResult,
    CheckStatus,
    Sensitivity,
    ToolInvocationId,
    ToolInvocationRef,
    VerificationDecision,
    VerificationFailureKind,
    VerificationId,
    VerificationResult,
)
from codereview_mas_contracts.base import NonEmptyText, StrictModel
from pydantic import Field

from .deep_checks import (
    DifferentialResult,
    FlakyClassification,
    FlakyResult,
    MutationResult,
    PropertyResult,
)
from .security import OsvVulnerability, SbomDocument, SecurityFinding, SecuritySeverity


class Phase3FactKind(StrEnum):
    DEPENDENCY_SCAN = "dependency_scan"
    SECRET_SCAN = "secret_scan"
    SBOM = "sbom"
    STATIC_SECURITY = "static_security"
    TOUCHED_MUTATION = "touched_mutation"
    PROPERTY_TEST = "property_test"
    DIFFERENTIAL_TEST = "differential_test"
    FLAKY_RERUN = "flaky_rerun"


class NamedFlakyResult(StrictModel):
    test_id: NonEmptyText
    result: FlakyResult
    historically_flaky: bool = False


class Phase3Evidence(StrictModel):
    dependencies: tuple[OsvVulnerability, ...] = Field(default=(), max_length=10_000)
    secrets: tuple[SecurityFinding, ...] = Field(default=(), max_length=10_000)
    sbom: SbomDocument
    static_security: tuple[SecurityFinding, ...] = Field(default=(), max_length=10_000)
    mutation: MutationResult | None = None
    properties: PropertyResult | None = None
    differential: DifferentialResult | None = None
    flaky: tuple[NamedFlakyResult, ...] = Field(default=(), max_length=256)


def _stable_uuid4(namespace: str, value: str) -> UUID:
    data = bytearray(hashlib.sha256(f"{namespace}\0{value}".encode()).digest()[:16])
    data[6] = (data[6] & 0x0F) | 0x40
    data[8] = (data[8] & 0x3F) | 0x80
    return UUID(bytes=bytes(data))


class Phase3PolicyGate:
    """Append artifact-backed Phase 3 facts and derive a deterministic decision."""

    def __init__(self, artifact_store: LocalArtifactStore) -> None:
        self._artifacts = artifact_store

    def evaluate(
        self,
        verification: VerificationResult,
        evidence: Phase3Evidence,
    ) -> VerificationResult:
        checks = tuple(self._build_checks(verification, evidence))
        decision, failure = self._decision(verification, checks, evidence.flaky)
        evidence_ref = self._artifacts.put_json(
            tenant_id=verification.tenant_id,
            kind=ArtifactKind.VERIFICATION,
            sensitivity=Sensitivity.INTERNAL,
            value={
                "phase": 3,
                "base_result": verification.result.model_dump(mode="json"),
                "environment_digest": verification.sandbox_image_digest,
                "evidence": evidence.model_dump(mode="json"),
                "checks": [check.model_dump(mode="json") for check in checks],
                "decision": decision.value,
                "failure_kind": failure.value if failure else None,
            },
        )
        key = f"{verification.verification_id}:{evidence_ref.content_hash}"
        return VerificationResult(
            verification_id=VerificationId(_stable_uuid4("phase3-verification", key)),
            tenant_id=verification.tenant_id,
            task_id=verification.task_id,
            candidate_id=verification.candidate_id,
            base_sha=verification.base_sha,
            baseline=verification.baseline,
            test_plan=verification.test_plan,
            result=evidence_ref,
            sandbox_image_digest=verification.sandbox_image_digest,
            checks=(*verification.checks, *checks),
            test_transitions=verification.test_transitions,
            coverage=verification.coverage,
            static_analysis=verification.static_analysis,
            flaky_tests=tuple(
                sorted(
                    {
                        *verification.flaky_tests,
                        *(
                            item.test_id
                            for item in evidence.flaky
                            if item.result.classification is FlakyClassification.SUSPECTED_FLAKY
                            or (
                                item.historically_flaky
                                and item.result.classification
                                is not FlakyClassification.STABLE_PASS
                            )
                        ),
                    }
                )
            ),
            hard_gate_passed=decision is VerificationDecision.PASS,
            decision=decision,
            failure_kind=failure,
            completed_at=verification.completed_at,
        )

    def _build_checks(
        self,
        verification: VerificationResult,
        evidence: Phase3Evidence,
    ) -> list[CheckResult]:
        checks = [
            self._check(
                verification,
                check_id="phase3-dependency-scan",
                kind=CheckKind.DEPENDENCY_SCAN,
                status=(
                    CheckStatus.FAILED
                    if any(
                        item.severity in {SecuritySeverity.HIGH, SecuritySeverity.CRITICAL}
                        for item in evidence.dependencies
                    )
                    else CheckStatus.PASSED
                ),
                failure_kind=(
                    VerificationFailureKind.SECURITY
                    if any(
                        item.severity in {SecuritySeverity.HIGH, SecuritySeverity.CRITICAL}
                        for item in evidence.dependencies
                    )
                    else None
                ),
                value={"vulnerabilities": evidence.dependencies},
                tool_name="osv-scanner",
            ),
            self._check(
                verification,
                check_id="phase3-secret-scan",
                kind=CheckKind.SECRET_SCAN,
                status=CheckStatus.FAILED if evidence.secrets else CheckStatus.PASSED,
                failure_kind=(VerificationFailureKind.SECURITY if evidence.secrets else None),
                value={"findings": evidence.secrets},
                tool_name="secret-scanner",
            ),
            self._check(
                verification,
                check_id="phase3-sbom",
                kind=CheckKind.SBOM,
                status=CheckStatus.PASSED,
                failure_kind=None,
                value=evidence.sbom,
                tool_name="spdx-sbom",
            ),
            self._check(
                verification,
                check_id="phase3-static-security",
                kind=CheckKind.STATIC_SECURITY,
                status=CheckStatus.FAILED if evidence.static_security else CheckStatus.PASSED,
                failure_kind=(
                    VerificationFailureKind.SECURITY if evidence.static_security else None
                ),
                value={"findings": evidence.static_security},
                tool_name="static-security",
            ),
        ]
        if evidence.mutation is not None:
            if evidence.mutation.budget_exhausted:
                status = CheckStatus.ERROR
                failure = VerificationFailureKind.BUDGET
            elif evidence.mutation.survived:
                status = CheckStatus.FAILED
                failure = VerificationFailureKind.TEST
            else:
                status = CheckStatus.PASSED
                failure = None
            checks.append(
                self._check(
                    verification,
                    check_id="phase3-touched-mutation",
                    kind=CheckKind.TOUCHED_MUTATION,
                    status=status,
                    failure_kind=failure,
                    value=evidence.mutation,
                    tool_name="ast-mutator",
                )
            )
        if evidence.properties is not None:
            checks.append(
                self._boolean_check(
                    verification,
                    check_id="phase3-property-test",
                    kind=CheckKind.PROPERTY_TEST,
                    passed=evidence.properties.passed,
                    value=evidence.properties,
                    tool_name="property-runner",
                )
            )
        if evidence.differential is not None:
            checks.append(
                self._boolean_check(
                    verification,
                    check_id="phase3-differential-test",
                    kind=CheckKind.DIFFERENTIAL_TEST,
                    passed=evidence.differential.passed,
                    value=evidence.differential,
                    tool_name="differential-runner",
                )
            )
        for item in evidence.flaky:
            if item.result.classification is FlakyClassification.SUSPECTED_FLAKY or (
                item.historically_flaky
                and item.result.classification is not FlakyClassification.STABLE_PASS
            ):
                status = CheckStatus.SUSPECTED_FLAKY
                failure = VerificationFailureKind.FLAKY
            elif item.result.classification is FlakyClassification.INCONCLUSIVE:
                status = CheckStatus.ERROR
                failure = VerificationFailureKind.BUDGET
            elif item.result.classification is FlakyClassification.STABLE_FAIL:
                status = CheckStatus.FAILED
                failure = VerificationFailureKind.TEST
            else:
                status = CheckStatus.PASSED
                failure = None
            checks.append(
                self._check(
                    verification,
                    check_id=f"phase3-flaky-{item.test_id}",
                    kind=CheckKind.FLAKY_RERUN,
                    status=status,
                    failure_kind=failure,
                    value=item,
                    tool_name="pytest-rerun",
                )
            )
        return checks

    def _boolean_check(
        self,
        verification: VerificationResult,
        *,
        check_id: str,
        kind: CheckKind,
        passed: bool,
        value: StrictModel,
        tool_name: str,
    ) -> CheckResult:
        return self._check(
            verification,
            check_id=check_id,
            kind=kind,
            status=CheckStatus.PASSED if passed else CheckStatus.FAILED,
            failure_kind=None if passed else VerificationFailureKind.TEST,
            value=value,
            tool_name=tool_name,
        )

    def _check(
        self,
        verification: VerificationResult,
        *,
        check_id: str,
        kind: CheckKind,
        status: CheckStatus,
        failure_kind: VerificationFailureKind | None,
        value: object,
        tool_name: str,
    ) -> CheckResult:
        if isinstance(value, StrictModel):
            serialized: object = value.model_dump(mode="json")
        elif isinstance(value, dict):
            serialized = {
                key: [
                    item.model_dump(mode="json") if isinstance(item, StrictModel) else item
                    for item in items
                ]
                if isinstance(items, tuple)
                else items
                for key, items in value.items()
            }
        else:
            serialized = value
        output = self._artifacts.put_json(
            tenant_id=verification.tenant_id,
            kind=ArtifactKind.TOOL_OUTPUT,
            sensitivity=Sensitivity.INTERNAL,
            value=serialized,
        )
        return CheckResult(
            check_id=check_id,
            kind=kind,
            status=status,
            duration_ms=0,
            output=output,
            failure_kind=failure_kind,
            tool=ToolInvocationRef(
                invocation_id=ToolInvocationId(
                    _stable_uuid4("phase3-tool", f"{check_id}:{output.content_hash}")
                ),
                tool_name=tool_name,
                tool_version="1.0.0-phase3",
            ),
            exit_code=0 if status is CheckStatus.PASSED else 1,
        )

    @staticmethod
    def _decision(
        verification: VerificationResult,
        checks: tuple[CheckResult, ...],
        flaky: tuple[NamedFlakyResult, ...],
    ) -> tuple[VerificationDecision, VerificationFailureKind | None]:
        failures = {check.failure_kind for check in checks if check.failure_kind is not None}
        if VerificationFailureKind.SECURITY in failures:
            return VerificationDecision.FAIL, VerificationFailureKind.SECURITY
        if VerificationFailureKind.BUDGET in failures:
            return VerificationDecision.INCONCLUSIVE, VerificationFailureKind.BUDGET
        if any(
            item.result.classification is FlakyClassification.SUSPECTED_FLAKY
            or (
                item.historically_flaky
                and item.result.classification is not FlakyClassification.STABLE_PASS
            )
            for item in flaky
        ):
            return VerificationDecision.HUMAN_REVIEW, VerificationFailureKind.FLAKY
        if VerificationFailureKind.TEST in failures:
            return VerificationDecision.FAIL, VerificationFailureKind.TEST
        if verification.decision is not VerificationDecision.PASS:
            return verification.decision, verification.failure_kind
        return VerificationDecision.PASS, None
