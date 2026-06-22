from datetime import UTC, datetime, timedelta
from pathlib import Path

from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_contracts.common import Budget, CodeLocation, ModelInvocationRef
from codereview_mas_contracts.enums import IssueCategory, Severity
from codereview_mas_contracts.ids import (
    HypothesisId,
    ModelInvocationId,
    RepositoryId,
    TaskId,
    TenantId,
)
from codereview_mas_contracts.phase1 import (
    HypothesisEvidenceClaim,
    ReviewHypothesis,
    ReviewHypothesisBatch,
)
from codereview_mas_model_gateway import (
    ModelGateway,
    ModelProfile,
    StaticFakeProvider,
    load_prompt_manifest,
)
from codereview_mas_observability import SpanName, Telemetry
from codereview_mas_workflow import (
    ExecutionControl,
    Phase1ReviewWorkflow,
    ReviewWorkflowResult,
    WorkflowLedger,
)
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from tests.helpers.git_fixture import create_pr_repository

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "tests" / "fixtures" / "python_pr"
NOW = datetime(2026, 6, 20, 10, 0, tzinfo=UTC)


def _hypotheses(tenant_id: TenantId, task_id: TaskId) -> ReviewHypothesisBatch:
    return ReviewHypothesisBatch(
        hypotheses=(
            ReviewHypothesis(
                hypothesis_id=HypothesisId.new(),
                tenant_id=tenant_id,
                task_id=task_id,
                category=IssueCategory.CORRECTNESS,
                severity=Severity.HIGH,
                confidence=0.98,
                title="Empty token is accepted",
                claim="The changed empty-token branch returns success.",
                impact="Unauthenticated callers can pass authentication.",
                affected_symbols=("src.auth.authenticate",),
                evidence_claims=(
                    HypothesisEvidenceClaim(
                        location=CodeLocation(
                            path="src/auth.py",
                            start_line=1,
                            end_line=4,
                            content_hash="sha256:" + "a" * 64,
                        ),
                        observation="The changed branch returns True for an empty token.",
                        expected_behavior="Empty tokens must be rejected.",
                    ),
                ),
                model_invocation=ModelInvocationRef(
                    invocation_id=ModelInvocationId.new(),
                    model_profile="review-fast-fixture",
                    model_name="fake-structured-reviewer",
                    prompt_id="review.correctness.python",
                    prompt_version="1.0.0",
                ),
            ),
        )
    )


def _workflow(
    tmp_path: Path, output: ReviewHypothesisBatch, telemetry: Telemetry | None = None
) -> tuple[Phase1ReviewWorkflow, StaticFakeProvider]:
    provider = StaticFakeProvider(output)
    profile = ModelProfile(
        profile_id="review-fast-fixture",
        provider="fake",
        model_name="fake-structured-reviewer",
        capabilities=("structured_output",),
        max_input_tokens=32_000,
        max_output_tokens=4_000,
        cost_per_input_token_microusd=0,
        cost_per_output_token_microusd=0,
    )
    prompt = next(
        item
        for item in load_prompt_manifest(ROOT / "prompts" / "manifest.yaml").prompts
        if item.prompt_id == "review.correctness.python"
    )
    return (
        Phase1ReviewWorkflow(
            artifact_store=LocalArtifactStore(tmp_path / "artifacts", telemetry=telemetry),
            model_gateway=ModelGateway(
                profiles={profile.profile_id: profile},
                provider=provider,
                repository_root=ROOT,
                telemetry=telemetry,
            ),
            prompt=prompt,
            ledger=WorkflowLedger(),
            now=lambda: NOW,
            telemetry=telemetry,
        ),
        provider,
    )


def _run(
    workflow: Phase1ReviewWorkflow,
    repository: Path,
    base_sha: str,
    head_sha: str,
    tenant_id: TenantId,
    task_id: TaskId,
    repository_id: RepositoryId,
) -> ReviewWorkflowResult:
    return workflow.run(
        repository_path=repository,
        allowed_repository_roots=(repository.parent,),
        tenant_id=tenant_id,
        task_id=task_id,
        repository_id=repository_id,
        base_ref=base_sha,
        head_ref=head_sha,
        idempotency_key=f"review:{task_id}",
        model_profile="review-fast-fixture",
        workflow_version="review-workflow-1",
        policy_version="phase1-policy-1",
        budget=Budget(
            max_model_tokens=40_000,
            max_tool_calls=16,
            max_cost_microusd=0,
            timeout_seconds=300,
        ),
        control=ExecutionControl(deadline=NOW + timedelta(minutes=5), now=lambda: NOW),
    )


def test_defect_fixture_produces_grounded_report_and_duplicate_is_idempotent(
    tmp_path: Path,
) -> None:
    repository, base_sha, head_sha = create_pr_repository(tmp_path / "fixture", FIXTURES / "defect")
    tenant_id = TenantId.new()
    task_id = TaskId.new()
    repository_id = RepositoryId.new()
    workflow, provider = _workflow(tmp_path, _hypotheses(tenant_id, task_id))

    first = _run(workflow, repository, base_sha, head_sha, tenant_id, task_id, repository_id)
    duplicate = _run(workflow, repository, base_sha, head_sha, tenant_id, task_id, repository_id)

    assert first == duplicate
    assert provider.calls == 1
    assert len(first.report.issues) == 1
    issue = first.report.issues[0]
    assert issue.location.path == "src/auth.py"
    assert issue.evidence[0].artifact.kind.value == "code_snapshot"
    assert first.report.json_artifact is not None
    assert first.report.markdown_artifact is not None
    assert first.report.provenance.prompt_version == "1.0.0"
    assert first.report.provenance.commit_sha == head_sha


def test_no_defect_refactor_produces_no_false_blocking_issue(tmp_path: Path) -> None:
    repository, base_sha, head_sha = create_pr_repository(
        tmp_path / "fixture", FIXTURES / "refactor"
    )
    tenant_id = TenantId.new()
    task_id = TaskId.new()
    workflow, _ = _workflow(tmp_path, ReviewHypothesisBatch())

    result = _run(
        workflow,
        repository,
        base_sha,
        head_sha,
        tenant_id,
        task_id,
        RepositoryId.new(),
    )

    assert result.report.issues == ()


def test_review_slice_emits_correlated_content_free_trace_chain(tmp_path: Path) -> None:
    repository, base_sha, head_sha = create_pr_repository(tmp_path / "fixture", FIXTURES / "defect")
    tenant_id = TenantId.new()
    task_id = TaskId.new()
    exporter = InMemorySpanExporter()
    telemetry = Telemetry(service_name="review-integration", exporter=exporter)
    workflow, _ = _workflow(tmp_path, _hypotheses(tenant_id, task_id), telemetry)
    _run(
        workflow,
        repository,
        base_sha,
        head_sha,
        tenant_id,
        task_id,
        RepositoryId.new(),
    )
    telemetry.shutdown()
    spans = exporter.get_finished_spans()
    names = {span.name for span in spans}
    assert {
        SpanName.REVIEW.value,
        SpanName.WORKFLOW.value,
        SpanName.TOOL.value,
        SpanName.MODEL.value,
        SpanName.ARTIFACT.value,
    }.issubset(names)
    assert len({span.context.trace_id for span in spans}) == 1
    serialized = str(tuple(span.attributes for span in spans)).lower()
    assert "empty token" not in serialized
    assert "prompt.text" not in serialized
