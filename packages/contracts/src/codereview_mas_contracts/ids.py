"""Strong UUIDv4 domain identifiers."""

from typing import Self
from uuid import UUID, uuid4

from pydantic import RootModel, model_validator


class Uuid4Id(RootModel[UUID]):
    """Base for non-interchangeable UUIDv4 identifiers."""

    @model_validator(mode="after")
    def require_uuid4(self) -> Self:
        if self.root.version != 4:
            raise ValueError("identifier must be UUIDv4")
        return self

    @classmethod
    def new(cls) -> Self:
        return cls(uuid4())

    def __str__(self) -> str:
        return str(self.root)


class TenantId(Uuid4Id):
    pass


class RepositoryId(Uuid4Id):
    pass


class SnapshotId(Uuid4Id):
    pass


class TaskId(Uuid4Id):
    pass


class CommandId(Uuid4Id):
    pass


class EventId(Uuid4Id):
    pass


class ArtifactId(Uuid4Id):
    pass


class EvidenceId(Uuid4Id):
    pass


class IssueId(Uuid4Id):
    pass


class CandidateId(Uuid4Id):
    pass


class VerificationId(Uuid4Id):
    pass


class PolicyDecisionId(Uuid4Id):
    pass


class MemoryId(Uuid4Id):
    pass


class ConflictSetId(Uuid4Id):
    pass


class SupersedesEdgeId(Uuid4Id):
    pass


class IndexVersionId(Uuid4Id):
    pass


class IndexShardId(Uuid4Id):
    pass


class MemoryUsageId(Uuid4Id):
    pass


class ModelInvocationId(Uuid4Id):
    pass


class ToolInvocationId(Uuid4Id):
    pass


class ContextPackId(Uuid4Id):
    pass


class HypothesisId(Uuid4Id):
    pass


class JudgementId(Uuid4Id):
    pass


class ReportId(Uuid4Id):
    pass


class WorkerRunId(Uuid4Id):
    pass


class AcpSessionId(Uuid4Id):
    pass


class AcpActionId(Uuid4Id):
    pass
