"""Thread-safe control-plane state and persistent-event view for the local MVP."""

import hashlib
import json
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from codereview_mas_artifacts import ArtifactNotFoundError, LocalArtifactStore
from codereview_mas_contracts.api import CreateReviewRequest, ReviewTaskResponse
from codereview_mas_contracts.base import NonEmptyText, StrictModel
from codereview_mas_contracts.common import ArtifactRef
from codereview_mas_contracts.enums import TaskStatus
from codereview_mas_contracts.ids import ArtifactId, EventId, IssueId, TaskId, TenantId
from codereview_mas_contracts.phase1 import ReviewReport


class ReviewNotFoundError(LookupError):
    pass


class IdempotencyConflictError(ValueError):
    pass


class InvalidStateError(ValueError):
    pass


class ArtifactUnavailableError(LookupError):
    pass


class TaskControlEventData(StrictModel):
    status: TaskStatus
    reason: NonEmptyText | None = None
    json_report: ArtifactRef | None = None
    markdown_report: ArtifactRef | None = None


@dataclass(frozen=True)
class ControlEvent:
    event_id: EventId
    task_id: TaskId
    sequence: int
    event_type: str
    occurred_at: datetime
    data_json: str


@dataclass
class _TaskRecord:
    response: ReviewTaskResponse
    request_hash: str
    idempotency_key: str
    request: CreateReviewRequest
    report: ReviewReport | None = None
    issue_decisions: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class AuditRecord:
    occurred_at: datetime
    tenant_id: TenantId
    subject_hash: str
    action: str
    task_id: TaskId | None = None


class ReviewControlStore:
    def __init__(self, artifact_store: LocalArtifactStore | None = None) -> None:
        self._lock = threading.RLock()
        self._tasks: dict[tuple[str, str], _TaskRecord] = {}
        self._idempotency: dict[tuple[str, str], TaskId] = {}
        self._events: dict[tuple[str, str], list[ControlEvent]] = {}
        self._artifact_store = artifact_store
        self._deliveries: dict[tuple[str, str], TaskId] = {}
        self._audit: list[AuditRecord] = []

    def create(
        self,
        *,
        tenant_id: TenantId,
        idempotency_key: str,
        request: CreateReviewRequest,
        now: datetime,
    ) -> ReviewTaskResponse:
        request_hash = hashlib.sha256(request.model_dump_json().encode("utf-8")).hexdigest()
        idempotency_scope = (str(tenant_id), idempotency_key)
        with self._lock:
            existing_id = self._idempotency.get(idempotency_scope)
            if existing_id is not None:
                record = self._record(tenant_id, existing_id)
                if record.request_hash != request_hash:
                    raise IdempotencyConflictError(
                        "Idempotency-Key was reused with a different request body"
                    )
                return record.response
            task_id = TaskId(_stable_uuid(f"task:{tenant_id}:{idempotency_key}"))
            response = ReviewTaskResponse(
                tenant_id=tenant_id,
                task_id=task_id,
                repository_id=request.repository_id,
                base_sha=request.base_sha,
                head_sha=request.head_sha,
                status=TaskStatus.QUEUED,
                version=1,
                created_at=now,
            )
            record = _TaskRecord(
                response=response,
                request_hash=request_hash,
                idempotency_key=idempotency_key,
                request=request,
            )
            self._tasks[(str(tenant_id), str(task_id))] = record
            self._idempotency[idempotency_scope] = task_id
            self._append_event(
                record,
                "codereview.task.created.v1",
                TaskControlEventData(status=TaskStatus.QUEUED),
                now,
            )
            return record.response

    def get(self, tenant_id: TenantId, task_id: TaskId) -> ReviewTaskResponse:
        with self._lock:
            return self._record(tenant_id, task_id).response

    def provenance(self, tenant_id: TenantId, task_id: TaskId) -> CreateReviewRequest:
        with self._lock:
            return self._record(tenant_id, task_id).request

    def cancel(
        self,
        *,
        tenant_id: TenantId,
        task_id: TaskId,
        reason: str,
        now: datetime,
    ) -> ReviewTaskResponse:
        with self._lock:
            record = self._record(tenant_id, task_id)
            if record.response.status in {
                TaskStatus.COMPLETED,
                TaskStatus.FAILED,
                TaskStatus.CANCELLED,
            }:
                raise InvalidStateError("terminal review cannot be cancelled")
            record.response = record.response.model_copy(
                update={
                    "status": TaskStatus.CANCELLED,
                    "version": record.response.version + 1,
                    "completed_at": now,
                }
            )
            self._append_event(
                record,
                "codereview.task.cancelled.v1",
                TaskControlEventData(status=TaskStatus.CANCELLED, reason=reason),
                now,
            )
            return record.response

    def publish_report(
        self,
        *,
        tenant_id: TenantId,
        task_id: TaskId,
        report: ReviewReport,
        now: datetime,
    ) -> None:
        """Accept externally produced Worker output; this method executes no repository code."""

        with self._lock:
            record = self._record(tenant_id, task_id)
            if report.tenant_id != tenant_id or report.task_id != task_id:
                raise ValueError("report scope does not match control-plane task")
            refs = (report.json_artifact, report.markdown_artifact)
            if self._artifact_store is None or any(ref is None for ref in refs):
                raise ArtifactUnavailableError("report Artifact Store validation is unavailable")
            try:
                for ref in refs:
                    assert ref is not None
                    self._artifact_store.get_bytes(ref)
            except ArtifactNotFoundError as error:
                raise ArtifactUnavailableError(
                    "report references an uncommitted Artifact"
                ) from error
            if record.response.status is TaskStatus.CANCELLED:
                raise InvalidStateError("late report for cancelled review was rejected")
            if record.report is not None:
                if record.report != report:
                    raise IdempotencyConflictError(
                        "task report was replaced with different content"
                    )
                return
            record.report = report
            record.response = record.response.model_copy(
                update={
                    "status": TaskStatus.COMPLETED,
                    "version": record.response.version + 1,
                    "completed_at": now,
                }
            )
            self._append_event(
                record,
                "codereview.task.completed.v1",
                TaskControlEventData(
                    status=TaskStatus.COMPLETED,
                    json_report=report.json_artifact,
                    markdown_report=report.markdown_artifact,
                ),
                now,
            )

    def retry(self, tenant_id: TenantId, task_id: TaskId, now: datetime) -> ReviewTaskResponse:
        with self._lock:
            record = self._record(tenant_id, task_id)
            if record.response.status not in {TaskStatus.FAILED, TaskStatus.CANCELLED}:
                raise InvalidStateError("only failed or cancelled reviews can be retried")
            record.response = record.response.model_copy(
                update={
                    "status": TaskStatus.QUEUED,
                    "version": record.response.version + 1,
                    "completed_at": None,
                }
            )
            self._append_event(
                record,
                "codereview.task.created.v1",
                TaskControlEventData(status=TaskStatus.QUEUED, reason="retry"),
                now,
            )
            return record.response

    def decide_issue(
        self,
        tenant_id: TenantId,
        task_id: TaskId,
        issue_id: IssueId,
        decision: str,
    ) -> None:
        with self._lock:
            record = self._record(tenant_id, task_id)
            if record.report is None or all(
                issue.issue_id != issue_id for issue in record.report.issues
            ):
                raise ReviewNotFoundError("issue was not found")
            key = str(issue_id)
            existing = record.issue_decisions.get(key)
            if existing is not None and existing != decision:
                raise IdempotencyConflictError("issue already has a conflicting human decision")
            record.issue_decisions[key] = decision

    def artifact(self, tenant_id: TenantId, artifact_id: ArtifactId) -> tuple[ArtifactRef, bytes]:
        if self._artifact_store is None:
            raise ArtifactUnavailableError("Artifact Store is unavailable")
        with self._lock:
            refs = (
                ref
                for record in self._tasks.values()
                if record.response.tenant_id == tenant_id and record.report is not None
                for ref in (record.report.json_artifact, record.report.markdown_artifact)
                if ref is not None and ref.artifact_id == artifact_id
            )
            ref = next(refs, None)
        if ref is None:
            raise ArtifactUnavailableError("Artifact is not authorized for this tenant")
        return ref, self._artifact_store.get_bytes(ref)

    def accept_delivery(
        self,
        *,
        provider: str,
        delivery_id: str,
        task_id: TaskId,
    ) -> tuple[TaskId, bool]:
        with self._lock:
            key = (provider, delivery_id)
            existing = self._deliveries.get(key)
            if existing is not None:
                return existing, True
            self._deliveries[key] = task_id
            return task_id, False

    def record_audit(self, record: AuditRecord) -> None:
        with self._lock:
            self._audit.append(record)

    def audit_records(self) -> tuple[AuditRecord, ...]:
        with self._lock:
            return tuple(self._audit)

    def report(self, tenant_id: TenantId, task_id: TaskId) -> ReviewReport:
        with self._lock:
            report = self._record(tenant_id, task_id).report
            if report is None:
                raise ReviewNotFoundError("report not available")
            return report

    def events(
        self,
        tenant_id: TenantId,
        task_id: TaskId,
        *,
        after_event_id: str | None,
    ) -> tuple[ControlEvent, ...]:
        with self._lock:
            events = tuple(self._events.get((str(tenant_id), str(task_id)), ()))
        if after_event_id is None:
            return events
        for index, event in enumerate(events):
            if str(event.event_id) == after_event_id:
                return events[index + 1 :]
        raise ReviewNotFoundError("event cursor is outside the retained stream")

    def _record(self, tenant_id: TenantId, task_id: TaskId) -> _TaskRecord:
        record = self._tasks.get((str(tenant_id), str(task_id)))
        if record is None:
            raise ReviewNotFoundError(str(task_id))
        return record

    def _append_event(
        self,
        record: _TaskRecord,
        event_type: str,
        data: TaskControlEventData,
        now: datetime,
    ) -> None:
        key = (str(record.response.tenant_id), str(record.response.task_id))
        events = self._events.setdefault(key, [])
        sequence = len(events) + 1
        event_id = EventId(
            _stable_uuid(f"event:{record.response.tenant_id}:{record.response.task_id}:{sequence}")
        )
        events.append(
            ControlEvent(
                event_id=event_id,
                task_id=record.response.task_id,
                sequence=sequence,
                event_type=event_type,
                occurred_at=now,
                data_json=json.dumps(
                    data.model_dump(mode="json"), sort_keys=True, separators=(",", ":")
                ),
            )
        )


def utc_now() -> datetime:
    return datetime.now(UTC)


def _stable_uuid(value: str) -> UUID:
    raw = hashlib.sha256(value.encode("utf-8")).digest()[:16]
    return UUID(bytes=raw, version=4)
