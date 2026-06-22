"""Constrained Patch proposals and deterministic Phase 2 ranking."""

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath
from uuid import UUID

from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_contracts import (
    CandidateId,
    CandidateScore,
    ContextPack,
    IssueStatus,
    ModelInvocationRef,
    PatchCandidate,
    PolicyDecision,
    PolicyDecisionId,
    PolicyDecisionKind,
    RepositoryId,
    ReviewIssue,
    Sensitivity,
    TargetBlob,
    TaskId,
    TenantId,
    VerificationResult,
)
from codereview_mas_contracts.enums import ArtifactKind
from codereview_mas_observability import SpanName, Telemetry


@dataclass(frozen=True, slots=True)
class PatchProposal:
    diff: str
    intent: str
    hypothesis: str
    assumptions: tuple[str, ...] = ()
    risk_flags: tuple[str, ...] = ()


def _stable_uuid4(namespace: str, content: bytes) -> UUID:
    payload = bytearray(hashlib.sha256(namespace.encode() + b"\0" + content).digest()[:16])
    payload[6] = (payload[6] & 0x0F) | 0x40
    payload[8] = (payload[8] & 0x3F) | 0x80
    return UUID(bytes=bytes(payload))


def _diff_scope(diff: str) -> tuple[tuple[str, ...], int]:
    paths: list[str] = []
    changed_lines = 0
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            match = re.fullmatch(r"diff --git a/(\S+) b/(\S+)", line)
            if match is None or match.group(1) != match.group(2):
                raise ValueError("renames and malformed diff paths are not supported")
            path = match.group(2)
            posix = PurePosixPath(path)
            if posix.is_absolute() or ".." in posix.parts or "\\" in path:
                raise ValueError("Patch path escapes the repository")
            paths.append(path)
        elif (line.startswith("+") and not line.startswith("+++")) or (
            line.startswith("-") and not line.startswith("---")
        ):
            changed_lines += 1
    unique_paths = tuple(dict.fromkeys(paths))
    if not unique_paths or changed_lines == 0:
        raise ValueError("Patch must contain a non-empty unified diff")
    return unique_paths, changed_lines


class PatchSynthesisService:
    def __init__(self, artifact_store: LocalArtifactStore) -> None:
        self._artifacts = artifact_store

    def synthesize(
        self,
        *,
        issue: ReviewIssue,
        context_pack: ContextPack,
        base_sha: str,
        target_blob_hashes: Mapping[str, str],
        proposals: Sequence[PatchProposal],
        generator: ModelInvocationRef,
        generator_version: str,
        allow_test_changes: bool = False,
    ) -> tuple[PatchCandidate, ...]:
        if issue.status is not IssueStatus.ACCEPTED:
            raise ValueError("Patch synthesis requires an accepted Issue")
        if issue.tenant_id != context_pack.tenant_id or issue.task_id != context_pack.task_id:
            raise ValueError("Issue and Context Pack scope must match")
        if context_pack.base_sha != base_sha:
            raise ValueError("Patch base SHA must match the Context Pack")
        if not 2 <= len(proposals) <= 3:
            raise ValueError("Patch synthesis requires two or three candidates")
        candidates: list[PatchCandidate] = []
        seen_diffs: set[str] = set()
        for proposal in proposals:
            if proposal.diff in seen_diffs:
                raise ValueError("Patch candidates must be distinct")
            seen_diffs.add(proposal.diff)
            paths, changed_lines = _diff_scope(proposal.diff)
            if len(paths) > 3 or changed_lines > 120:
                raise ValueError("Patch exceeds the Phase 2 file or line budget")
            if not allow_test_changes and any(
                path.startswith(("tests/", "test/")) or PathSuffix.is_test(path) for path in paths
            ):
                raise ValueError("candidate test changes are denied by policy")
            if any(path not in target_blob_hashes for path in paths):
                raise ValueError("every changed file requires a verified target blob")
            content = proposal.diff.encode("utf-8")
            diff_ref = self._artifacts.put_bytes(
                tenant_id=issue.tenant_id,
                kind=ArtifactKind.PATCH,
                media_type="text/x-diff",
                sensitivity=Sensitivity.INTERNAL,
                content=content,
            )
            candidates.append(
                PatchCandidate(
                    candidate_id=CandidateId(_stable_uuid4("patch-candidate", content)),
                    tenant_id=issue.tenant_id,
                    task_id=issue.task_id,
                    issue_id=issue.issue_id,
                    base_sha=base_sha,
                    diff=diff_ref,
                    target_blobs=tuple(
                        TargetBlob(path=path, blob_sha=target_blob_hashes[path]) for path in paths
                    ),
                    changed_files=paths,
                    changed_lines=changed_lines,
                    intent=proposal.intent,
                    hypothesis=proposal.hypothesis,
                    assumptions=proposal.assumptions,
                    risk_flags=proposal.risk_flags,
                    generator=generator,
                    generator_version=generator_version,
                )
            )
        return tuple(candidates)


class PathSuffix:
    @staticmethod
    def is_test(path: str) -> bool:
        name = PurePosixPath(path).name
        return name.startswith("test_") or name.endswith("_test.py")


class DeterministicPatchPolicy:
    def __init__(self, *, policy_version: str, telemetry: Telemetry | None = None) -> None:
        self._version = policy_version
        self._telemetry = telemetry

    def decide(
        self,
        *,
        tenant_id: TenantId,
        repository_id: RepositoryId,
        task_id: TaskId,
        results: Sequence[VerificationResult],
        changed_lines: Mapping[str, int],
    ) -> PolicyDecision:
        if self._telemetry is None:
            return self._decide(
                tenant_id=tenant_id,
                repository_id=repository_id,
                task_id=task_id,
                results=results,
                changed_lines=changed_lines,
            )
        with self._telemetry.span(
            SpanName.POLICY,
            attributes={
                "tenant.id": str(tenant_id),
                "repo.id": str(repository_id),
                "task.id": str(task_id),
                "policy.version": self._version,
            },
        ):
            return self._decide(
                tenant_id=tenant_id,
                repository_id=repository_id,
                task_id=task_id,
                results=results,
                changed_lines=changed_lines,
            )

    def _decide(
        self,
        *,
        tenant_id: TenantId,
        repository_id: RepositoryId,
        task_id: TaskId,
        results: Sequence[VerificationResult],
        changed_lines: Mapping[str, int],
    ) -> PolicyDecision:
        ordered = sorted(results, key=lambda result: str(result.candidate_id))
        if len({str(result.candidate_id) for result in ordered}) != len(ordered):
            raise ValueError("candidate verification results must be unique")
        survivors: list[tuple[VerificationResult, int]] = []
        failed: list[CandidateScore] = []
        for result in ordered:
            if result.tenant_id != tenant_id or result.task_id != task_id:
                raise ValueError("verification scope does not match policy scope")
            if not result.hard_gate_passed:
                failed.append(
                    CandidateScore(
                        candidate_id=result.candidate_id,
                        hard_gate_passed=False,
                        reasons=("Candidate failed a deterministic hard gate.",),
                    )
                )
                continue
            coverage = result.coverage
            if coverage is None:
                raise ValueError("hard-gate survivor requires diff coverage")
            minimality = max(0, 100_000 - min(changed_lines[str(result.candidate_id)], 120) * 500)
            score = (
                int(coverage.diff_line_coverage * 500_000)
                + int(coverage.diff_branch_coverage * 300_000)
                + minimality
                + (100_000 if coverage.total_coverage_delta >= 0 else 0)
            )
            survivors.append((result, score))
        survivors.sort(key=lambda item: (-item[1], str(item[0].candidate_id)))
        ranked = [
            CandidateScore(
                candidate_id=result.candidate_id,
                hard_gate_passed=True,
                rank=index,
                score_micropoints=score,
                reasons=("Candidate passed all hard gates and was ranked deterministically.",),
            )
            for index, (result, score) in enumerate(survivors, start=1)
        ]
        scores = tuple(ranked + sorted(failed, key=lambda score: str(score.candidate_id)))
        selected = ranked[0].candidate_id if ranked else None
        decision = PolicyDecisionKind.ALLOW if selected is not None else PolicyDecisionKind.DENY
        fingerprint = json.dumps(
            {
                "policy": self._version,
                "repository": str(repository_id),
                "task": str(task_id),
                "results": [result.model_dump(mode="json") for result in ordered],
                "changed_lines": sorted(changed_lines.items()),
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
        return PolicyDecision(
            decision_id=PolicyDecisionId(_stable_uuid4("patch-policy", fingerprint)),
            tenant_id=tenant_id,
            repository_id=repository_id,
            task_id=task_id,
            decision=decision,
            policy_version=self._version,
            reasons=(
                "At least one candidate passed every hard gate."
                if selected is not None
                else "No candidate passed every hard gate.",
            ),
            verification_ids=tuple(result.verification_id for result in ordered),
            candidate_scores=scores,
            selected_candidate_id=selected,
        )
