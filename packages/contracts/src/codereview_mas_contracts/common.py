"""Common contract objects shared across commands, events, and domain models."""

from typing import Annotated

from pydantic import Field, StringConstraints, model_validator

from .base import GitSha, NonEmptyText, SemVer, Sha256Digest, ShortText, StrictModel
from .enums import ArtifactKind, Sensitivity
from .ids import (
    ArtifactId,
    ModelInvocationId,
    RepositoryId,
    TenantId,
    ToolInvocationId,
)

RepoUrl = Annotated[str, StringConstraints(pattern=r"^https://[^\s]+$")]
TraceParent = Annotated[
    str,
    StringConstraints(pattern=r"^00-[0-9a-f]{32}-[0-9a-f]{16}-[0-9a-f]{2}$"),
]


class RepositoryRef(StrictModel):
    tenant_id: TenantId
    repository_id: RepositoryId
    clone_url: RepoUrl


class CommitRef(StrictModel):
    repository: RepositoryRef
    sha: GitSha


class CodeLocation(StrictModel):
    path: Annotated[str, StringConstraints(min_length=1, max_length=4096)]
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    content_hash: Sha256Digest

    @model_validator(mode="after")
    def validate_line_range(self) -> CodeLocation:
        if self.end_line < self.start_line:
            raise ValueError("end_line must be greater than or equal to start_line")
        if self.path.startswith(("/", "\\")) or ".." in self.path.replace("\\", "/").split("/"):
            raise ValueError("path must be repository-relative and traversal-free")
        return self


class SymbolRef(StrictModel):
    language: ShortText
    qualified_name: NonEmptyText
    location: CodeLocation


class ArtifactRef(StrictModel):
    tenant_id: TenantId
    artifact_id: ArtifactId
    kind: ArtifactKind
    content_hash: Sha256Digest
    media_type: Annotated[str, StringConstraints(pattern=r"^[a-z0-9.+-]+/[a-z0-9.+-]+$")]
    size_bytes: int = Field(ge=0)
    sensitivity: Sensitivity


class TraceContext(StrictModel):
    traceparent: TraceParent
    tracestate: Annotated[str, StringConstraints(max_length=512)] | None = None


class Budget(StrictModel):
    max_model_tokens: int = Field(ge=0)
    max_tool_calls: int = Field(ge=0)
    max_cost_microusd: int = Field(ge=0)
    timeout_seconds: int = Field(gt=0, le=86_400)


class ProducerMetadata(StrictModel):
    name: ShortText
    version: SemVer
    instance_id: ShortText


class ModelInvocationRef(StrictModel):
    invocation_id: ModelInvocationId
    model_profile: ShortText
    model_name: ShortText
    prompt_id: ShortText
    prompt_version: SemVer


class ToolInvocationRef(StrictModel):
    invocation_id: ToolInvocationId
    tool_name: ShortText
    tool_version: SemVer


class RetryAdvice(StrictModel):
    retryable: bool
    retry_after_seconds: int | None = Field(default=None, ge=0, le=86_400)
    max_attempts: int = Field(ge=1, le=100)


class ErrorDetail(StrictModel):
    code: Annotated[str, StringConstraints(pattern=r"^[A-Z][A-Z0-9_]{2,63}$")]
    message: NonEmptyText
    retry: RetryAdvice
