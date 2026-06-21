from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.issue_category import check_issue_category
from ..models.issue_category import IssueCategory
from ..models.issue_status import check_issue_status
from ..models.issue_status import IssueStatus
from ..models.novelty import check_novelty
from ..models.novelty import Novelty
from ..models.severity import check_severity
from ..models.severity import Severity
from ..types import UNSET, Unset
from typing import cast
from uuid import UUID

if TYPE_CHECKING:
    from ..models.code_location import CodeLocation
    from ..models.evidence import Evidence
    from ..models.tool_invocation_ref import ToolInvocationRef


T = TypeVar("T", bound="ReviewIssue")


@_attrs_define
class ReviewIssue:
    category: IssueCategory
    claim: str
    confidence: float
    evidence: list[Evidence]
    fingerprint: str
    impact: str
    issue_id: UUID
    location: CodeLocation
    novelty: Novelty
    severity: Severity
    status: IssueStatus
    task_id: UUID
    tenant_id: UUID
    title: str
    affected_symbols: list[str] | Unset = UNSET
    counter_evidence: list[Evidence] | Unset = UNSET
    detector_versions: list[ToolInvocationRef] | Unset = UNSET
    proposed_fix_intent: None | str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        from ..models.code_location import CodeLocation
        from ..models.evidence import Evidence
        from ..models.tool_invocation_ref import ToolInvocationRef

        category: str = self.category

        claim = self.claim

        confidence = self.confidence

        evidence = []
        for evidence_item_data in self.evidence:
            evidence_item = evidence_item_data.to_dict()
            evidence.append(evidence_item)

        fingerprint = self.fingerprint

        impact = self.impact

        issue_id = str(self.issue_id)

        location = self.location.to_dict()

        novelty: str = self.novelty

        severity: str = self.severity

        status: str = self.status

        task_id = str(self.task_id)

        tenant_id = str(self.tenant_id)

        title = self.title

        affected_symbols: list[str] | Unset = UNSET
        if not isinstance(self.affected_symbols, Unset):
            affected_symbols = self.affected_symbols

        counter_evidence: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.counter_evidence, Unset):
            counter_evidence = []
            for counter_evidence_item_data in self.counter_evidence:
                counter_evidence_item = counter_evidence_item_data.to_dict()
                counter_evidence.append(counter_evidence_item)

        detector_versions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.detector_versions, Unset):
            detector_versions = []
            for detector_versions_item_data in self.detector_versions:
                detector_versions_item = detector_versions_item_data.to_dict()
                detector_versions.append(detector_versions_item)

        proposed_fix_intent: None | str | Unset
        if isinstance(self.proposed_fix_intent, Unset):
            proposed_fix_intent = UNSET
        else:
            proposed_fix_intent = self.proposed_fix_intent

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "category": category,
                "claim": claim,
                "confidence": confidence,
                "evidence": evidence,
                "fingerprint": fingerprint,
                "impact": impact,
                "issue_id": issue_id,
                "location": location,
                "novelty": novelty,
                "severity": severity,
                "status": status,
                "task_id": task_id,
                "tenant_id": tenant_id,
                "title": title,
            }
        )
        if affected_symbols is not UNSET:
            field_dict["affected_symbols"] = affected_symbols
        if counter_evidence is not UNSET:
            field_dict["counter_evidence"] = counter_evidence
        if detector_versions is not UNSET:
            field_dict["detector_versions"] = detector_versions
        if proposed_fix_intent is not UNSET:
            field_dict["proposed_fix_intent"] = proposed_fix_intent

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.code_location import CodeLocation
        from ..models.evidence import Evidence
        from ..models.tool_invocation_ref import ToolInvocationRef

        d = dict(src_dict)
        category = check_issue_category(d.pop("category"))

        claim = d.pop("claim")

        confidence = d.pop("confidence")

        evidence = []
        _evidence = d.pop("evidence")
        for evidence_item_data in _evidence:
            evidence_item = Evidence.from_dict(evidence_item_data)

            evidence.append(evidence_item)

        fingerprint = d.pop("fingerprint")

        impact = d.pop("impact")

        issue_id = UUID(d.pop("issue_id"))

        location = CodeLocation.from_dict(d.pop("location"))

        novelty = check_novelty(d.pop("novelty"))

        severity = check_severity(d.pop("severity"))

        status = check_issue_status(d.pop("status"))

        task_id = UUID(d.pop("task_id"))

        tenant_id = UUID(d.pop("tenant_id"))

        title = d.pop("title")

        affected_symbols = cast(list[str], d.pop("affected_symbols", UNSET))

        _counter_evidence = d.pop("counter_evidence", UNSET)
        counter_evidence: list[Evidence] | Unset = UNSET
        if _counter_evidence is not UNSET:
            counter_evidence = []
            for counter_evidence_item_data in _counter_evidence:
                counter_evidence_item = Evidence.from_dict(counter_evidence_item_data)

                counter_evidence.append(counter_evidence_item)

        _detector_versions = d.pop("detector_versions", UNSET)
        detector_versions: list[ToolInvocationRef] | Unset = UNSET
        if _detector_versions is not UNSET:
            detector_versions = []
            for detector_versions_item_data in _detector_versions:
                detector_versions_item = ToolInvocationRef.from_dict(detector_versions_item_data)

                detector_versions.append(detector_versions_item)

        def _parse_proposed_fix_intent(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        proposed_fix_intent = _parse_proposed_fix_intent(d.pop("proposed_fix_intent", UNSET))

        review_issue = cls(
            category=category,
            claim=claim,
            confidence=confidence,
            evidence=evidence,
            fingerprint=fingerprint,
            impact=impact,
            issue_id=issue_id,
            location=location,
            novelty=novelty,
            severity=severity,
            status=status,
            task_id=task_id,
            tenant_id=tenant_id,
            title=title,
            affected_symbols=affected_symbols,
            counter_evidence=counter_evidence,
            detector_versions=detector_versions,
            proposed_fix_intent=proposed_fix_intent,
        )

        return review_issue
