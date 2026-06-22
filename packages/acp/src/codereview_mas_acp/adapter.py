"""Versioned ACP adapter; clients consume explicit mappings rather than guessing."""

from dataclasses import dataclass, field
from datetime import datetime

from codereview_mas_contracts.ids import (
    CandidateId,
    EventId,
    IssueId,
    TaskId,
    TenantId,
    VerificationId,
)
from codereview_mas_contracts.phase5 import (
    AcpActionAudit,
    AcpActionRequest,
    AcpCapability,
    AcpNegotiationRequest,
    AcpNegotiationResponse,
    AcpUIEvent,
    AcpUIEventKind,
    AcpWorkspaceRef,
)


class AcpNegotiationError(ValueError):
    pass


class ProjectionCursorError(LookupError):
    pass


EVENT_TYPE_TO_UI_KIND: dict[str, AcpUIEventKind] = {
    "codereview.review.started.v1": AcpUIEventKind.REVIEW_STARTED,
    "codereview.issue.accepted.v1": AcpUIEventKind.ISSUE_ACCEPTED,
    "codereview.patch.candidate.completed.v1": AcpUIEventKind.PATCH_CANDIDATE_COMPLETED,
    "codereview.verification.progressed.v1": AcpUIEventKind.VERIFICATION_PROGRESSED,
    "codereview.policy.decision.completed.v1": AcpUIEventKind.POLICY_DECISION_COMPLETED,
    "codereview.review.cancelled.v1": AcpUIEventKind.REVIEW_CANCELLED,
}


@dataclass
class IdeProjection:
    task_id: TaskId
    last_sequence: int = 0
    seen_event_ids: set[str] = field(default_factory=set)
    issue_ids: set[str] = field(default_factory=set)
    candidate_ids: set[str] = field(default_factory=set)
    verification_progress: dict[str, int] = field(default_factory=dict)
    decision: str | None = None
    cancelled: bool = False

    def apply(self, event: AcpUIEvent) -> None:
        if event.task_id != self.task_id:
            raise ValueError("ACP event task does not match projection")
        event_key = str(event.event_id)
        if event_key in self.seen_event_ids:
            return
        if event.sequence != self.last_sequence + 1:
            raise ProjectionCursorError("ACP event sequence is not contiguous")
        if event.kind is AcpUIEventKind.ISSUE_ACCEPTED:
            assert event.issue_id is not None
            self.issue_ids.add(str(event.issue_id))
        elif event.kind is AcpUIEventKind.PATCH_CANDIDATE_COMPLETED:
            assert event.candidate_id is not None
            self.candidate_ids.add(str(event.candidate_id))
        elif event.kind is AcpUIEventKind.VERIFICATION_PROGRESSED:
            assert event.verification_id is not None and event.progress_percent is not None
            self.verification_progress[str(event.verification_id)] = event.progress_percent
        elif event.kind is AcpUIEventKind.POLICY_DECISION_COMPLETED:
            self.decision = event.decision
        elif event.kind is AcpUIEventKind.REVIEW_CANCELLED:
            self.cancelled = True
        self.seen_event_ids.add(event_key)
        self.last_sequence = event.sequence


class AcpAdapter:
    protocol_version = "1.0.0"
    capabilities = tuple(AcpCapability)

    def negotiate(self, request: AcpNegotiationRequest) -> AcpNegotiationResponse:
        if self.protocol_version not in request.supported_versions:
            raise AcpNegotiationError("no mutually supported ACP protocol version")
        supported = tuple(
            capability
            for capability in request.requested_capabilities
            if capability in self.capabilities
        )
        if not supported:
            raise AcpNegotiationError("no mutually supported ACP capability")
        return AcpNegotiationResponse(
            selected_version=self.protocol_version,
            capabilities=supported,
            server_name="codereview-mas",
        )

    @staticmethod
    def validate_workspace(workspace: AcpWorkspaceRef) -> AcpWorkspaceRef:
        return workspace

    @staticmethod
    def map_event_type(event_type: str) -> AcpUIEventKind:
        try:
            return EVENT_TYPE_TO_UI_KIND[event_type]
        except KeyError as error:
            raise ValueError("ACP event type is not mapped for protocol v1") from error

    @staticmethod
    def reconnect(
        events: tuple[AcpUIEvent, ...], after_event_id: EventId | None
    ) -> tuple[AcpUIEvent, ...]:
        if after_event_id is None:
            return events
        for index, event in enumerate(events):
            if event.event_id == after_event_id:
                return events[index + 1 :]
        raise ProjectionCursorError("ACP reconnect cursor is outside retained events")

    @staticmethod
    def rebuild(task_id: TaskId, events: tuple[AcpUIEvent, ...]) -> IdeProjection:
        projection = IdeProjection(task_id=task_id)
        for event in events:
            projection.apply(event)
        return projection


class ActionLedger:
    def __init__(self) -> None:
        self._audits: dict[tuple[str, str, str], AcpActionAudit] = {}

    def record(
        self,
        request: AcpActionRequest,
        *,
        now: datetime,
        accepted: bool,
        outcome: str,
    ) -> AcpActionAudit:
        key = (str(request.tenant_id), str(request.session_id), request.idempotency_key)
        existing = self._audits.get(key)
        if existing is not None:
            if existing.request != request:
                raise ValueError("ACP action idempotency key was reused with different content")
            return existing
        audit = AcpActionAudit(
            request=request,
            occurred_at=now,
            accepted=accepted,
            outcome=outcome,
        )
        self._audits[key] = audit
        return audit

    def for_scope(self, tenant_id: TenantId, task_id: TaskId) -> tuple[AcpActionAudit, ...]:
        return tuple(
            audit
            for audit in self._audits.values()
            if audit.request.tenant_id == tenant_id and audit.request.task_id == task_id
        )


__all__ = [
    "EVENT_TYPE_TO_UI_KIND",
    "AcpAdapter",
    "AcpNegotiationError",
    "ActionLedger",
    "CandidateId",
    "IdeProjection",
    "IssueId",
    "ProjectionCursorError",
    "VerificationId",
]
