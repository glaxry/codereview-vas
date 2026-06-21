from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.verification_decision import check_verification_decision
from ..models.verification_decision import VerificationDecision
from ..models.verification_failure_kind import check_verification_failure_kind
from ..models.verification_failure_kind import VerificationFailureKind
from ..types import UNSET, Unset
from typing import cast
from uuid import UUID
import datetime

if TYPE_CHECKING:
    from ..models.artifact_ref import ArtifactRef
    from ..models.check_result import CheckResult
    from ..models.coverage_delta import CoverageDelta
    from ..models.static_analysis_delta import StaticAnalysisDelta
    from ..models.test_transition import TestTransition


T = TypeVar("T", bound="VerificationResult")


@_attrs_define
class VerificationResult:
    base_sha: str
    baseline: ArtifactRef
    candidate_id: UUID
    checks: list[CheckResult]
    completed_at: datetime.datetime
    decision: VerificationDecision
    hard_gate_passed: bool
    result: ArtifactRef
    sandbox_image_digest: str
    task_id: UUID
    tenant_id: UUID
    test_plan: ArtifactRef
    verification_id: UUID
    coverage: CoverageDelta | None | Unset = UNSET
    failure_kind: None | Unset | VerificationFailureKind = UNSET
    flaky_tests: list[str] | Unset = UNSET
    static_analysis: None | StaticAnalysisDelta | Unset = UNSET
    test_transitions: list[TestTransition] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.artifact_ref import ArtifactRef
        from ..models.check_result import CheckResult
        from ..models.coverage_delta import CoverageDelta
        from ..models.static_analysis_delta import StaticAnalysisDelta
        from ..models.test_transition import TestTransition

        base_sha = self.base_sha

        baseline = self.baseline.to_dict()

        candidate_id = str(self.candidate_id)

        checks = []
        for checks_item_data in self.checks:
            checks_item = checks_item_data.to_dict()
            checks.append(checks_item)

        completed_at = self.completed_at.isoformat()

        decision: str = self.decision

        hard_gate_passed = self.hard_gate_passed

        result = self.result.to_dict()

        sandbox_image_digest = self.sandbox_image_digest

        task_id = str(self.task_id)

        tenant_id = str(self.tenant_id)

        test_plan = self.test_plan.to_dict()

        verification_id = str(self.verification_id)

        coverage: dict[str, Any] | None | Unset
        if isinstance(self.coverage, Unset):
            coverage = UNSET
        elif isinstance(self.coverage, CoverageDelta):
            coverage = self.coverage.to_dict()
        else:
            coverage = self.coverage

        failure_kind: None | str | Unset
        if isinstance(self.failure_kind, Unset):
            failure_kind = UNSET
        elif isinstance(self.failure_kind, str):
            failure_kind = self.failure_kind
        else:
            failure_kind = self.failure_kind

        flaky_tests: list[str] | Unset = UNSET
        if not isinstance(self.flaky_tests, Unset):
            flaky_tests = self.flaky_tests

        static_analysis: dict[str, Any] | None | Unset
        if isinstance(self.static_analysis, Unset):
            static_analysis = UNSET
        elif isinstance(self.static_analysis, StaticAnalysisDelta):
            static_analysis = self.static_analysis.to_dict()
        else:
            static_analysis = self.static_analysis

        test_transitions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.test_transitions, Unset):
            test_transitions = []
            for test_transitions_item_data in self.test_transitions:
                test_transitions_item = test_transitions_item_data.to_dict()
                test_transitions.append(test_transitions_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "base_sha": base_sha,
                "baseline": baseline,
                "candidate_id": candidate_id,
                "checks": checks,
                "completed_at": completed_at,
                "decision": decision,
                "hard_gate_passed": hard_gate_passed,
                "result": result,
                "sandbox_image_digest": sandbox_image_digest,
                "task_id": task_id,
                "tenant_id": tenant_id,
                "test_plan": test_plan,
                "verification_id": verification_id,
            }
        )
        if coverage is not UNSET:
            field_dict["coverage"] = coverage
        if failure_kind is not UNSET:
            field_dict["failure_kind"] = failure_kind
        if flaky_tests is not UNSET:
            field_dict["flaky_tests"] = flaky_tests
        if static_analysis is not UNSET:
            field_dict["static_analysis"] = static_analysis
        if test_transitions is not UNSET:
            field_dict["test_transitions"] = test_transitions

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.artifact_ref import ArtifactRef
        from ..models.check_result import CheckResult
        from ..models.coverage_delta import CoverageDelta
        from ..models.static_analysis_delta import StaticAnalysisDelta
        from ..models.test_transition import TestTransition

        d = dict(src_dict)
        base_sha = d.pop("base_sha")

        baseline = ArtifactRef.from_dict(d.pop("baseline"))

        candidate_id = UUID(d.pop("candidate_id"))

        checks = []
        _checks = d.pop("checks")
        for checks_item_data in _checks:
            checks_item = CheckResult.from_dict(checks_item_data)

            checks.append(checks_item)

        completed_at = datetime.datetime.fromisoformat(d.pop("completed_at"))

        decision = check_verification_decision(d.pop("decision"))

        hard_gate_passed = d.pop("hard_gate_passed")

        result = ArtifactRef.from_dict(d.pop("result"))

        sandbox_image_digest = d.pop("sandbox_image_digest")

        task_id = UUID(d.pop("task_id"))

        tenant_id = UUID(d.pop("tenant_id"))

        test_plan = ArtifactRef.from_dict(d.pop("test_plan"))

        verification_id = UUID(d.pop("verification_id"))

        def _parse_coverage(data: object) -> CoverageDelta | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                coverage_type_0 = CoverageDelta.from_dict(data)

                return coverage_type_0
            except TypeError, ValueError, AttributeError, KeyError:
                pass
            return cast(CoverageDelta | None | Unset, data)

        coverage = _parse_coverage(d.pop("coverage", UNSET))

        def _parse_failure_kind(data: object) -> None | Unset | VerificationFailureKind:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                failure_kind_type_0 = check_verification_failure_kind(data)

                return failure_kind_type_0
            except TypeError, ValueError, AttributeError, KeyError:
                pass
            return cast(None | Unset | VerificationFailureKind, data)

        failure_kind = _parse_failure_kind(d.pop("failure_kind", UNSET))

        flaky_tests = cast(list[str], d.pop("flaky_tests", UNSET))

        def _parse_static_analysis(data: object) -> None | StaticAnalysisDelta | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                static_analysis_type_0 = StaticAnalysisDelta.from_dict(data)

                return static_analysis_type_0
            except TypeError, ValueError, AttributeError, KeyError:
                pass
            return cast(None | StaticAnalysisDelta | Unset, data)

        static_analysis = _parse_static_analysis(d.pop("static_analysis", UNSET))

        _test_transitions = d.pop("test_transitions", UNSET)
        test_transitions: list[TestTransition] | Unset = UNSET
        if _test_transitions is not UNSET:
            test_transitions = []
            for test_transitions_item_data in _test_transitions:
                test_transitions_item = TestTransition.from_dict(test_transitions_item_data)

                test_transitions.append(test_transitions_item)

        verification_result = cls(
            base_sha=base_sha,
            baseline=baseline,
            candidate_id=candidate_id,
            checks=checks,
            completed_at=completed_at,
            decision=decision,
            hard_gate_passed=hard_gate_passed,
            result=result,
            sandbox_image_digest=sandbox_image_digest,
            task_id=task_id,
            tenant_id=tenant_id,
            test_plan=test_plan,
            verification_id=verification_id,
            coverage=coverage,
            failure_kind=failure_kind,
            flaky_tests=flaky_tests,
            static_analysis=static_analysis,
            test_transitions=test_transitions,
        )

        return verification_result
