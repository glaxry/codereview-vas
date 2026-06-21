"""FastAPI routes over the control-plane store; no execution-plane imports."""

from collections.abc import Iterator
from typing import Annotated

from codereview_mas_contracts.api import (
    CancelReviewRequest,
    CreateReviewRequest,
    IssueListResponse,
    PatchListResponse,
    ReportResponse,
    ReviewAcceptedResponse,
    ReviewActionRequest,
    ReviewTaskResponse,
    VerificationListResponse,
    VersionResponse,
    WebhookAcceptedResponse,
)
from codereview_mas_contracts.base import IdempotencyKey, StrictModel
from codereview_mas_contracts.ids import ArtifactId, IssueId, TaskId, TenantId
from fastapi import Depends, FastAPI, Header, Query, Request, Response, Security, status
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import TypeAdapter, ValidationError

from .security import (
    ApiPrincipal,
    ApiSecurityConfig,
    FixedWindowRateLimiter,
    authenticate,
    subject_hash,
    verify_webhook,
)
from .store import (
    ArtifactUnavailableError,
    AuditRecord,
    IdempotencyConflictError,
    InvalidStateError,
    ReviewControlStore,
    ReviewNotFoundError,
    utc_now,
)


class ProblemDetail(StrictModel):
    type: str
    title: str
    status: int
    code: str
    detail: str
    retryable: bool


class HealthResponse(StrictModel):
    status: str


class ProblemException(Exception):
    """Internal exception carrying an RFC 9457-style problem response."""

    def __init__(self, problem: ProblemDetail) -> None:
        self.problem = problem
        super().__init__(problem.detail)


def _problem(status_code: int, code: str, detail: str) -> ProblemException:
    problem = ProblemDetail(
        type=f"https://errors.codereview-mas.dev/{code.lower().replace('_', '-')}",
        title=code.replace("_", " ").title(),
        status=status_code,
        code=code,
        detail=detail,
        retryable=False,
    )
    return ProblemException(problem)


def create_app(
    store: ReviewControlStore | None = None,
    security_config: ApiSecurityConfig | None = None,
) -> FastAPI:
    state = store or ReviewControlStore()
    security_config = security_config or ApiSecurityConfig.local_test()
    limiter = FixedWindowRateLimiter(security_config.requests_per_minute)
    bearer = HTTPBearer(auto_error=False)
    app = FastAPI(title="CodeReview-MAS API", version="2.0.0", docs_url=None, redoc_url=None)
    app.state.review_store = state

    @app.exception_handler(ProblemException)
    async def problem_exception_handler(
        _request: Request,
        error: Exception,
    ) -> JSONResponse:
        if not isinstance(error, ProblemException):
            raise error
        return JSONResponse(
            status_code=error.problem.status,
            content=error.problem.model_dump(mode="json"),
            media_type="application/problem+json",
        )

    def get_store() -> ReviewControlStore:
        return state

    def principal(
        credentials: Annotated[HTTPAuthorizationCredentials | None, Security(bearer)],
    ) -> ApiPrincipal:
        if credentials is None or credentials.scheme.lower() != "bearer":
            raise _problem(401, "AUTHENTICATION_REQUIRED", "Bearer authentication is required")
        authenticated = authenticate(security_config, credentials.credentials)
        if authenticated is None:
            raise _problem(401, "INVALID_CREDENTIALS", "Bearer token is invalid")
        if not limiter.allow(authenticated.subject):
            raise _problem(429, "RATE_LIMITED", "request rate limit exceeded")
        return authenticated

    def tenant_id(
        x_tenant_id: Annotated[str, Header(alias="X-Tenant-ID")],
        authenticated: Annotated[ApiPrincipal, Depends(principal)],
    ) -> TenantId:
        try:
            tenant = TenantId.model_validate(x_tenant_id)
        except ValueError as error:
            raise _problem(400, "INVALID_TENANT", "X-Tenant-ID must be a UUIDv4") from error
        if authenticated.tenant_id is not None and authenticated.tenant_id != tenant:
            raise _problem(403, "TENANT_ACCESS_DENIED", "token is not valid for this tenant")
        return tenant

    Store = Annotated[ReviewControlStore, Depends(get_store)]
    Tenant = Annotated[TenantId, Depends(tenant_id)]
    Principal = Annotated[ApiPrincipal, Depends(principal)]

    def require_role(authenticated: ApiPrincipal, role: str) -> None:
        if role not in authenticated.roles:
            raise _problem(403, "ROLE_REQUIRED", f"required role: {role}")

    @app.post(
        "/api/v2/reviews",
        response_model=ReviewAcceptedResponse,
        status_code=status.HTTP_202_ACCEPTED,
        operation_id="createReview",
    )
    def create_review(
        request: CreateReviewRequest,
        tenant: Tenant,
        authenticated: Principal,
        repository: Store,
        idempotency_key: Annotated[str, Header(alias="Idempotency-Key")],
    ) -> ReviewAcceptedResponse:
        require_role(authenticated, "review:write")
        try:
            validated_key = TypeAdapter(IdempotencyKey).validate_python(idempotency_key)
            response = repository.create(
                tenant_id=tenant,
                idempotency_key=validated_key,
                request=request,
                now=utc_now(),
            )
        except ValidationError as error:
            raise _problem(400, "INVALID_IDEMPOTENCY_KEY", "Idempotency-Key is invalid") from error
        except IdempotencyConflictError as error:
            raise _problem(409, "IDEMPOTENCY_CONFLICT", str(error)) from error
        repository.record_audit(
            AuditRecord(
                occurred_at=utc_now(),
                tenant_id=tenant,
                subject_hash=subject_hash(authenticated.subject),
                action="review.create",
                task_id=response.task_id,
            )
        )
        return ReviewAcceptedResponse(
            task_id=response.task_id,
            status=response.status,
            idempotency_key=validated_key,
        )

    @app.get(
        "/api/v2/reviews/{task_id}",
        response_model=ReviewTaskResponse,
        operation_id="getReview",
    )
    def get_review(
        task_id: str, tenant: Tenant, authenticated: Principal, repository: Store
    ) -> ReviewTaskResponse:
        require_role(authenticated, "review:read")
        try:
            return repository.get(tenant, _task_id(task_id))
        except ReviewNotFoundError as error:
            raise _problem(404, "REVIEW_NOT_FOUND", "review task was not found") from error

    @app.get(
        "/api/v2/reviews/{task_id}/issues",
        response_model=IssueListResponse,
        operation_id="listReviewIssues",
    )
    def list_issues(
        task_id: str, tenant: Tenant, authenticated: Principal, repository: Store
    ) -> IssueListResponse:
        require_role(authenticated, "review:read")
        try:
            typed_task_id = _task_id(task_id)
            report = repository.report(tenant, typed_task_id)
        except ReviewNotFoundError as error:
            raise _problem(404, "ISSUES_NOT_FOUND", "review issues are not available") from error
        return IssueListResponse(task_id=typed_task_id, issues=report.issues)

    @app.get(
        "/api/v2/reviews/{task_id}/report",
        response_model=ReportResponse,
        operation_id="getReviewReport",
    )
    def get_report(
        task_id: str, tenant: Tenant, authenticated: Principal, repository: Store
    ) -> ReportResponse:
        require_role(authenticated, "review:read")
        try:
            typed_task_id = _task_id(task_id)
            report = repository.report(tenant, typed_task_id)
        except ReviewNotFoundError as error:
            raise _problem(404, "REPORT_NOT_FOUND", "review report is not available") from error
        if report.json_artifact is None or report.markdown_artifact is None:
            raise _problem(409, "REPORT_INCOMPLETE", "report artifacts are incomplete")
        return ReportResponse(
            task_id=typed_task_id,
            json_report=report.json_artifact,
            markdown_report=report.markdown_artifact,
        )

    @app.get(
        "/api/v2/reviews/{task_id}/patches",
        response_model=PatchListResponse,
        operation_id="listPatchCandidates",
    )
    def list_patches(
        task_id: str, tenant: Tenant, authenticated: Principal, repository: Store
    ) -> PatchListResponse:
        require_role(authenticated, "review:read")
        typed_task_id = _task_id(task_id)
        try:
            repository.get(tenant, typed_task_id)
        except ReviewNotFoundError as error:
            raise _problem(404, "REVIEW_NOT_FOUND", "review task was not found") from error
        return PatchListResponse(task_id=typed_task_id)

    @app.get(
        "/api/v2/reviews/{task_id}/verifications",
        response_model=VerificationListResponse,
        operation_id="listVerifications",
    )
    def list_verifications(
        task_id: str, tenant: Tenant, authenticated: Principal, repository: Store
    ) -> VerificationListResponse:
        require_role(authenticated, "review:read")
        typed_task_id = _task_id(task_id)
        try:
            repository.get(tenant, typed_task_id)
        except ReviewNotFoundError as error:
            raise _problem(404, "REVIEW_NOT_FOUND", "review task was not found") from error
        return VerificationListResponse(task_id=typed_task_id)

    @app.post(
        "/api/v2/reviews/{task_id}:cancel",
        response_model=ReviewTaskResponse,
        operation_id="cancelReview",
    )
    def cancel_review(
        task_id: str,
        request: CancelReviewRequest,
        tenant: Tenant,
        authenticated: Principal,
        repository: Store,
    ) -> ReviewTaskResponse:
        require_role(authenticated, "review:write")
        try:
            return repository.cancel(
                tenant_id=tenant,
                task_id=_task_id(task_id),
                reason=request.reason,
                now=utc_now(),
            )
        except ReviewNotFoundError as error:
            raise _problem(404, "REVIEW_NOT_FOUND", "review task was not found") from error
        except InvalidStateError as error:
            raise _problem(409, "REVIEW_STATE_CONFLICT", str(error)) from error

    @app.get(
        "/api/v2/reviews/{task_id}/events",
        response_class=StreamingResponse,
        operation_id="streamReviewEvents",
    )
    def stream_events(
        task_id: str,
        tenant: Tenant,
        repository: Store,
        authenticated: Principal,
        after: Annotated[str | None, Query()] = None,
        last_event_id: Annotated[str | None, Header(alias="Last-Event-ID")] = None,
    ) -> StreamingResponse:
        require_role(authenticated, "review:read")
        if after is not None and last_event_id is not None and after != last_event_id:
            raise _problem(400, "EVENT_CURSOR_CONFLICT", "after and Last-Event-ID disagree")
        cursor = after or last_event_id
        try:
            events = repository.events(tenant, _task_id(task_id), after_event_id=cursor)
        except ReviewNotFoundError as error:
            raise _problem(404, "EVENT_CURSOR_NOT_FOUND", str(error)) from error

        def render() -> Iterator[str]:
            for event in events:
                yield (
                    f"id: {event.event_id}\nevent: {event.event_type}\ndata: {event.data_json}\n\n"
                )
            yield ": heartbeat\n\n"

        return StreamingResponse(
            render(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.get("/health", operation_id="health")
    def health() -> HealthResponse:
        return HealthResponse(status="ok")

    @app.get("/ready", operation_id="readiness")
    def readiness() -> HealthResponse:
        return HealthResponse(status="ready")

    @app.get("/version", response_model=VersionResponse, operation_id="version")
    def version() -> VersionResponse:
        return VersionResponse(api_version="2.0.0", contract_version="1.0.0", phase="phase1")

    @app.post(
        "/api/v2/reviews/{task_id}:retry",
        response_model=ReviewTaskResponse,
        operation_id="retryReview",
    )
    def retry_review(
        task_id: str, tenant: Tenant, authenticated: Principal, repository: Store
    ) -> ReviewTaskResponse:
        require_role(authenticated, "review:write")
        try:
            return repository.retry(tenant, _task_id(task_id), utc_now())
        except (ReviewNotFoundError, InvalidStateError) as error:
            raise _problem(409, "REVIEW_RETRY_CONFLICT", str(error)) from error

    @app.post(
        "/api/v2/reviews/{task_id}/issues/{issue_id}:approve",
        status_code=status.HTTP_204_NO_CONTENT,
        operation_id="approveIssue",
    )
    def approve_issue(
        task_id: str,
        issue_id: str,
        _request: ReviewActionRequest,
        tenant: Tenant,
        authenticated: Principal,
        repository: Store,
    ) -> Response:
        require_role(authenticated, "review:write")
        try:
            repository.decide_issue(tenant, _task_id(task_id), _issue_id(issue_id), "approved")
        except ReviewNotFoundError as error:
            raise _problem(404, "ISSUE_NOT_FOUND", "review issue was not found") from error
        return Response(status_code=204)

    @app.post(
        "/api/v2/reviews/{task_id}/issues/{issue_id}:reject",
        status_code=status.HTTP_204_NO_CONTENT,
        operation_id="rejectIssue",
    )
    def reject_issue(
        task_id: str,
        issue_id: str,
        _request: ReviewActionRequest,
        tenant: Tenant,
        authenticated: Principal,
        repository: Store,
    ) -> Response:
        require_role(authenticated, "review:write")
        try:
            repository.decide_issue(tenant, _task_id(task_id), _issue_id(issue_id), "rejected")
        except ReviewNotFoundError as error:
            raise _problem(404, "ISSUE_NOT_FOUND", "review issue was not found") from error
        return Response(status_code=204)

    @app.get("/api/v2/artifacts/{artifact_id}", operation_id="downloadArtifact")
    def download_artifact(
        artifact_id: str,
        tenant: Tenant,
        authenticated: Principal,
        repository: Store,
    ) -> Response:
        require_role(authenticated, "artifact:read")
        try:
            ref, body = repository.artifact(tenant, _artifact_id(artifact_id))
        except ArtifactUnavailableError as error:
            raise _problem(404, "ARTIFACT_NOT_FOUND", str(error)) from error
        return Response(content=body, media_type=ref.media_type)

    @app.post(
        "/api/v2/webhooks/github",
        response_model=WebhookAcceptedResponse,
        operation_id="ingestGitHubWebhook",
    )
    async def github_webhook(
        request: Request,
        repository: Store,
        x_tenant_id: Annotated[str, Header(alias="X-Tenant-ID")],
        x_github_delivery: Annotated[str, Header(alias="X-GitHub-Delivery")],
        x_hub_signature_256: Annotated[str, Header(alias="X-Hub-Signature-256")],
    ) -> WebhookAcceptedResponse:
        body = await request.body()
        if not verify_webhook(security_config, body, x_hub_signature_256):
            raise _problem(401, "INVALID_WEBHOOK_SIGNATURE", "Webhook signature is invalid")
        try:
            tenant = TenantId.model_validate(x_tenant_id)
            payload = CreateReviewRequest.model_validate_json(body)
            created = repository.create(
                tenant_id=tenant,
                idempotency_key=f"github:{x_github_delivery}",
                request=payload,
                now=utc_now(),
            )
        except (ValueError, ValidationError) as error:
            raise _problem(400, "INVALID_WEBHOOK", "Webhook payload is invalid") from error
        task_id, duplicate = repository.accept_delivery(
            provider="github", delivery_id=x_github_delivery, task_id=created.task_id
        )
        return WebhookAcceptedResponse(
            delivery_id=x_github_delivery,
            task_id=task_id,
            duplicate=duplicate,
        )

    return app


def _task_id(value: str) -> TaskId:
    try:
        return TaskId.model_validate(value)
    except ValueError as error:
        raise _problem(400, "INVALID_TASK_ID", "task_id must be a UUIDv4") from error


def _issue_id(value: str) -> IssueId:
    try:
        return IssueId.model_validate(value)
    except ValueError as error:
        raise _problem(400, "INVALID_ISSUE_ID", "issue_id must be a UUIDv4") from error


def _artifact_id(value: str) -> ArtifactId:
    try:
        return ArtifactId.model_validate(value)
    except ValueError as error:
        raise _problem(400, "INVALID_ARTIFACT_ID", "artifact_id must be a UUIDv4") from error
