"""Git diff to grounded Issue and immutable report vertical slice."""

import hashlib
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from uuid import UUID

from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_code_intelligence import (
    AnalysisLimits,
    SafeGitRepository,
    analyze_python_changes,
)
from codereview_mas_contracts.common import ArtifactRef, Budget, CodeLocation
from codereview_mas_contracts.domain import Evidence, ReviewIssue
from codereview_mas_contracts.enums import (
    ArtifactKind,
    EvidenceKind,
    IssueStatus,
    JudgementDecision,
    Novelty,
    Sensitivity,
    TrustLabel,
)
from codereview_mas_contracts.ids import (
    ContextPackId,
    EvidenceId,
    IssueId,
    JudgementId,
    ReportId,
    RepositoryId,
    TaskId,
    TenantId,
)
from codereview_mas_contracts.phase1 import (
    ContextBudget,
    ContextItem,
    ContextPack,
    IssueJudgement,
    IssueJudgementBatch,
    PromptContextContent,
    ReviewHypothesisBatch,
    ReviewPromptInput,
    ReviewProvenance,
    ReviewReport,
)
from codereview_mas_model_gateway import ModelGateway, PromptEntry
from codereview_mas_observability import SpanName, Telemetry

from .control import ExecutionControl


@dataclass(frozen=True)
class ReviewWorkflowResult:
    report: ReviewReport
    change_set_artifact: ArtifactRef
    context_pack_artifact: ArtifactRef
    hypotheses_artifact: ArtifactRef
    judgements_artifact: ArtifactRef
    invocation_metadata_artifact: ArtifactRef


@dataclass
class WorkflowLedger:
    completed: dict[str, ReviewWorkflowResult] = field(default_factory=dict)
    task_keys: dict[str, str] = field(default_factory=dict)

    def find(self, idempotency_key: str) -> ReviewWorkflowResult | None:
        return self.completed.get(idempotency_key)

    def remember(
        self,
        *,
        task_id: TaskId,
        idempotency_key: str,
        result: ReviewWorkflowResult,
    ) -> None:
        task_key = str(task_id)
        existing_key = self.task_keys.get(task_key)
        if existing_key is not None and existing_key != idempotency_key:
            raise ValueError("task_id was reused with a different idempotency key")
        self.task_keys[task_key] = idempotency_key
        self.completed.setdefault(idempotency_key, result)


class Phase1ReviewWorkflow:
    def __init__(
        self,
        *,
        artifact_store: LocalArtifactStore,
        model_gateway: ModelGateway,
        prompt: PromptEntry,
        ledger: WorkflowLedger,
        now: Callable[[], datetime],
        telemetry: Telemetry | None = None,
    ) -> None:
        self._artifacts = artifact_store
        self._gateway = model_gateway
        self._prompt = prompt
        self._ledger = ledger
        self._now = now
        self._telemetry = telemetry

    def run(
        self,
        *,
        repository_path: Path,
        allowed_repository_roots: tuple[Path, ...],
        tenant_id: TenantId,
        task_id: TaskId,
        repository_id: RepositoryId,
        base_ref: str,
        head_ref: str,
        idempotency_key: str,
        model_profile: str,
        workflow_version: str,
        policy_version: str,
        budget: Budget,
        control: ExecutionControl,
        limits: AnalysisLimits | None = None,
    ) -> ReviewWorkflowResult:
        if self._telemetry is None:
            return self._run(
                repository_path=repository_path,
                allowed_repository_roots=allowed_repository_roots,
                tenant_id=tenant_id,
                task_id=task_id,
                repository_id=repository_id,
                base_ref=base_ref,
                head_ref=head_ref,
                idempotency_key=idempotency_key,
                model_profile=model_profile,
                workflow_version=workflow_version,
                policy_version=policy_version,
                budget=budget,
                control=control,
                limits=limits,
            )
        with self._telemetry.span(
            SpanName.REVIEW,
            attributes={
                "tenant.id": str(tenant_id),
                "repo.id": str(repository_id),
                "task.id": str(task_id),
                "workflow.version": workflow_version,
                "policy.version": policy_version,
            },
        ):
            with self._telemetry.span(
                SpanName.WORKFLOW,
                attributes={
                    "tenant.id": str(tenant_id),
                    "repo.id": str(repository_id),
                    "task.id": str(task_id),
                    "workflow.version": workflow_version,
                },
            ):
                return self._run(
                    repository_path=repository_path,
                    allowed_repository_roots=allowed_repository_roots,
                    tenant_id=tenant_id,
                    task_id=task_id,
                    repository_id=repository_id,
                    base_ref=base_ref,
                    head_ref=head_ref,
                    idempotency_key=idempotency_key,
                    model_profile=model_profile,
                    workflow_version=workflow_version,
                    policy_version=policy_version,
                    budget=budget,
                    control=control,
                    limits=limits,
                )

    def _run(
        self,
        *,
        repository_path: Path,
        allowed_repository_roots: tuple[Path, ...],
        tenant_id: TenantId,
        task_id: TaskId,
        repository_id: RepositoryId,
        base_ref: str,
        head_ref: str,
        idempotency_key: str,
        model_profile: str,
        workflow_version: str,
        policy_version: str,
        budget: Budget,
        control: ExecutionControl,
        limits: AnalysisLimits | None = None,
    ) -> ReviewWorkflowResult:
        duplicate = self._ledger.find(idempotency_key)
        if duplicate is not None:
            return duplicate
        limits = limits or AnalysisLimits()
        control.checkpoint()
        repository = SafeGitRepository(
            repository_path,
            allowed_roots=allowed_repository_roots,
            timeout_seconds=min(30, budget.timeout_seconds),
        )
        if self._telemetry is None:
            analysis = analyze_python_changes(
                repository,
                tenant_id=tenant_id,
                task_id=task_id,
                repository_id=repository_id,
                base_ref=base_ref,
                head_ref=head_ref,
                limits=limits,
            )
        else:
            with self._telemetry.span(
                SpanName.TOOL,
                attributes={
                    "tenant.id": str(tenant_id),
                    "repo.id": str(repository_id),
                    "task.id": str(task_id),
                    "tool.name": "python-change-intelligence",
                    "tool.version": "1.0.0",
                },
            ):
                analysis = analyze_python_changes(
                    repository,
                    tenant_id=tenant_id,
                    task_id=task_id,
                    repository_id=repository_id,
                    base_ref=base_ref,
                    head_ref=head_ref,
                    limits=limits,
                )
        control.checkpoint()
        change_set_ref = self._artifacts.put_json(
            tenant_id=tenant_id,
            kind=ArtifactKind.TOOL_OUTPUT,
            sensitivity=Sensitivity.CONFIDENTIAL,
            value=analysis.change_set.model_dump(mode="json"),
        )
        context_items: list[ContextItem] = []
        prompt_contents: list[PromptContextContent] = []
        for source in analysis.sources:
            artifact = self._artifacts.put_bytes(
                tenant_id=tenant_id,
                kind=ArtifactKind.CODE_SNAPSHOT,
                media_type="text/x-python",
                sensitivity=Sensitivity.CONFIDENTIAL,
                content=source.content,
            )
            context_items.append(
                ContextItem(
                    artifact=artifact,
                    path=source.path,
                    line_start=source.line_start,
                    line_end=source.line_end,
                    symbol=source.symbol,
                    relation=source.relation,
                    retrieval_score=source.score,
                    trust=source.trust,
                )
            )
            prompt_contents.append(
                PromptContextContent(
                    path=source.path,
                    line_start=source.line_start,
                    line_end=source.line_end,
                    content=source.content.decode("utf-8"),
                    trust=TrustLabel.UNTRUSTED_REPOSITORY_CONTENT,
                )
            )
        used_bytes = sum(len(source.content) for source in analysis.sources)
        context_pack = ContextPack(
            context_pack_id=ContextPackId(_stable_uuid(f"context:{tenant_id}:{task_id}")),
            tenant_id=tenant_id,
            task_id=task_id,
            repository_id=repository_id,
            base_sha=analysis.change_set.base_sha,
            head_sha=analysis.change_set.head_sha,
            task="review-python-changes",
            items=tuple(context_items),
            budget=ContextBudget(
                max_items=max(1, limits.max_symbols),
                max_symbols=max(1, limits.max_symbols),
                max_graph_depth=limits.max_graph_depth,
                max_bytes=limits.max_context_bytes,
                max_estimated_tokens=max(1, limits.max_context_bytes // 4),
                used_bytes=used_bytes,
                used_estimated_tokens=used_bytes // 4,
                truncated=(
                    len(analysis.change_set.changed_symbols) >= limits.max_symbols
                    or used_bytes >= limits.max_context_bytes
                ),
            ),
            change_set_artifact=change_set_ref,
        )
        context_ref = self._artifacts.put_json(
            tenant_id=tenant_id,
            kind=ArtifactKind.CONTEXT_PACK,
            sensitivity=Sensitivity.CONFIDENTIAL,
            value=context_pack.model_dump(mode="json"),
        )
        prompt_input = ReviewPromptInput(
            context_pack=context_pack,
            contents=tuple(prompt_contents),
            strategy_id="correctness.python.v1",
        )
        control.checkpoint()
        invocation = self._gateway.invoke_structured(
            profile_id=model_profile,
            prompt=self._prompt,
            input_value=prompt_input,
            output_model=ReviewHypothesisBatch,
            budget=budget,
        )
        hypotheses = ReviewHypothesisBatch(
            hypotheses=tuple(
                hypothesis.model_copy(
                    update={
                        "tenant_id": tenant_id,
                        "task_id": task_id,
                        "model_invocation": invocation.metadata.invocation,
                    }
                )
                for hypothesis in invocation.output.hypotheses
            )
        )
        hypotheses_ref = self._artifacts.put_json(
            tenant_id=tenant_id,
            kind=ArtifactKind.TOOL_OUTPUT,
            sensitivity=Sensitivity.CONFIDENTIAL,
            value=hypotheses.model_dump(mode="json"),
        )
        invocation_metadata_ref = self._artifacts.put_json(
            tenant_id=tenant_id,
            kind=ArtifactKind.TOOL_OUTPUT,
            sensitivity=Sensitivity.INTERNAL,
            value=invocation.metadata.model_dump(mode="json"),
        )
        control.checkpoint()
        judgements = judge_hypotheses(
            hypotheses=hypotheses,
            context_pack=context_pack,
            change_set=analysis.change_set,
        )
        judgements_ref = self._artifacts.put_json(
            tenant_id=tenant_id,
            kind=ArtifactKind.TOOL_OUTPUT,
            sensitivity=Sensitivity.CONFIDENTIAL,
            value=judgements.model_dump(mode="json"),
        )
        accepted = tuple(
            judgement.issue
            for judgement in judgements.judgements
            if judgement.issue is not None and judgement.decision is JudgementDecision.ACCEPTED
        )
        report_without_refs = ReviewReport(
            report_id=ReportId(_stable_uuid(f"report:{tenant_id}:{task_id}")),
            tenant_id=tenant_id,
            task_id=task_id,
            repository_id=repository_id,
            base_sha=analysis.change_set.base_sha,
            head_sha=analysis.change_set.head_sha,
            generated_at=self._now(),
            issues=accepted,
            provenance=ReviewProvenance(
                workflow_version=workflow_version,
                policy_version=policy_version,
                commit_sha=analysis.change_set.head_sha,
                prompt_id=invocation.metadata.invocation.prompt_id,
                prompt_version=invocation.metadata.invocation.prompt_version,
                model_profile=invocation.metadata.invocation.model_profile,
                model_name=invocation.metadata.invocation.model_name,
                tool_versions=analysis.change_set.tool_invocations,
            ),
            invocation_metadata_artifact=invocation_metadata_ref,
        )
        json_ref = self._artifacts.put_json(
            tenant_id=tenant_id,
            kind=ArtifactKind.REPORT,
            sensitivity=Sensitivity.INTERNAL,
            value=report_without_refs.model_dump(mode="json"),
        )
        markdown_ref = self._artifacts.put_bytes(
            tenant_id=tenant_id,
            kind=ArtifactKind.REPORT,
            media_type="text/markdown",
            sensitivity=Sensitivity.INTERNAL,
            content=_render_markdown(report_without_refs).encode("utf-8"),
        )
        report = report_without_refs.model_copy(
            update={"json_artifact": json_ref, "markdown_artifact": markdown_ref}
        )
        result = ReviewWorkflowResult(
            report=report,
            change_set_artifact=change_set_ref,
            context_pack_artifact=context_ref,
            hypotheses_artifact=hypotheses_ref,
            judgements_artifact=judgements_ref,
            invocation_metadata_artifact=invocation_metadata_ref,
        )
        control.checkpoint()
        self._ledger.remember(
            task_id=task_id,
            idempotency_key=idempotency_key,
            result=result,
        )
        return result


def judge_hypotheses(
    *,
    hypotheses: ReviewHypothesisBatch,
    context_pack: ContextPack,
    change_set: object,
) -> IssueJudgementBatch:
    from codereview_mas_contracts.phase1 import ChangeSet

    typed_change_set = ChangeSet.model_validate(change_set)
    context_by_path = {item.path: item for item in context_pack.items}
    changed_ranges = {
        (file.path, hunk.new_start, hunk.new_start + max(0, hunk.new_lines - 1))
        for file in typed_change_set.files
        for hunk in file.hunks
        if hunk.new_lines > 0
    }
    judgements: list[IssueJudgement] = []
    for hypothesis in hypotheses.hypotheses:
        claim = hypothesis.evidence_claims[0]
        item = context_by_path.get(claim.location.path)
        changed = any(
            path == claim.location.path
            and claim.location.start_line <= end
            and claim.location.end_line >= start
            for path, start, end in changed_ranges
        )
        if item is None or not changed:
            judgements.append(
                IssueJudgement(
                    judgement_id=JudgementId(
                        _stable_uuid(f"judge:{hypothesis.hypothesis_id}:rejected")
                    ),
                    tenant_id=hypothesis.tenant_id,
                    task_id=hypothesis.task_id,
                    hypothesis_id=hypothesis.hypothesis_id,
                    decision=JudgementDecision.REJECTED,
                    grounded=False,
                    reasons=("The claim is not grounded in a changed Context Pack location.",),
                )
            )
            continue
        location = CodeLocation(
            path=claim.location.path,
            start_line=claim.location.start_line,
            end_line=claim.location.end_line,
            content_hash=item.artifact.content_hash,
        )
        evidence = Evidence(
            evidence_id=EvidenceId(_stable_uuid(f"evidence:{hypothesis.hypothesis_id}")),
            tenant_id=hypothesis.tenant_id,
            task_id=hypothesis.task_id,
            kind=EvidenceKind.CODE,
            summary=claim.observation,
            artifact=item.artifact,
            location=location,
            strength=0.95,
        )
        symbol = hypothesis.affected_symbols[0] if hypothesis.affected_symbols else location.path
        fingerprint = (
            "sha256:"
            + hashlib.sha256(
                (
                    f"{typed_change_set.repository_id}:{hypothesis.category.value}:"
                    f"{symbol}:{hypothesis.title}"
                ).encode()
            ).hexdigest()
        )
        issue = ReviewIssue(
            issue_id=IssueId(_stable_uuid(f"issue:{fingerprint}")),
            tenant_id=hypothesis.tenant_id,
            task_id=hypothesis.task_id,
            fingerprint=fingerprint,
            category=hypothesis.category,
            severity=hypothesis.severity,
            confidence=hypothesis.confidence,
            novelty=Novelty.INTRODUCED,
            title=hypothesis.title,
            claim=hypothesis.claim,
            location=location,
            affected_symbols=hypothesis.affected_symbols,
            evidence=(evidence,),
            impact=hypothesis.impact,
            detector_versions=typed_change_set.tool_invocations,
            status=IssueStatus.ACCEPTED,
        )
        judgements.append(
            IssueJudgement(
                judgement_id=JudgementId(
                    _stable_uuid(f"judge:{hypothesis.hypothesis_id}:accepted")
                ),
                tenant_id=hypothesis.tenant_id,
                task_id=hypothesis.task_id,
                hypothesis_id=hypothesis.hypothesis_id,
                decision=JudgementDecision.ACCEPTED,
                grounded=True,
                reasons=(
                    "The claim intersects a changed hunk and cites immutable source evidence.",
                ),
                evidence=(evidence,),
                issue=issue,
            )
        )
    return IssueJudgementBatch(judgements=tuple(judgements))


def _render_markdown(report: ReviewReport) -> str:
    lines = ["# CodeReview-MAS Review Report", ""]
    if not report.issues:
        lines.extend(["No grounded issues were accepted for this change.", ""])
    for issue in report.issues:
        lines.extend(
            [
                f"## {issue.severity.value.upper()}: {issue.title}",
                "",
                f"- Location: `{issue.location.path}:{issue.location.start_line}`",
                f"- Confidence: {issue.confidence:.2f}",
                f"- Evidence: `{issue.evidence[0].artifact.content_hash}`",
                "",
                issue.claim,
                "",
                f"Impact: {issue.impact}",
                "",
            ]
        )
    return "\n".join(lines)


def _stable_uuid(value: str) -> UUID:
    raw = hashlib.sha256(value.encode("utf-8")).digest()[:16]
    return UUID(bytes=raw, version=4)
