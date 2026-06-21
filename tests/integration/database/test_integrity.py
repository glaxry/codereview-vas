from dataclasses import dataclass
from uuid import UUID, uuid4

import pytest
from codereview_mas_persistence.schema import (
    artifacts,
    evidence_links,
    issues,
    patch_candidates,
    policy_decision_verifications,
    policy_decisions,
    repositories,
    repository_snapshots,
    review_tasks,
    tenants,
    verification_runs,
)
from sqlalchemy import Engine, delete, insert, select
from sqlalchemy.exc import IntegrityError

HASH = "sha256:" + "a" * 64
BASE_SHA = "b" * 40
HEAD_SHA = "c" * 40


@dataclass(frozen=True)
class Seed:
    tenant_id: UUID
    task_a: UUID
    task_b: UUID
    artifact_id: UUID
    issue_id: UUID


def _seed(engine: Engine) -> Seed:
    tenant_id = uuid4()
    repository_id = uuid4()
    snapshot_id = uuid4()
    task_a = uuid4()
    task_b = uuid4()
    artifact_id = uuid4()
    issue_id = uuid4()
    with engine.begin() as connection:
        connection.execute(insert(tenants).values(id=tenant_id, name=f"tenant-{tenant_id}"))
        connection.execute(
            insert(repositories).values(
                id=repository_id,
                tenant_id=tenant_id,
                clone_url="https://example.test/integrity.git",
            )
        )
        connection.execute(
            insert(repository_snapshots).values(
                id=snapshot_id,
                tenant_id=tenant_id,
                repository_id=repository_id,
                base_sha=BASE_SHA,
                head_sha=HEAD_SHA,
            )
        )
        for task_id in (task_a, task_b):
            connection.execute(
                insert(review_tasks).values(
                    id=task_id,
                    tenant_id=tenant_id,
                    repository_id=repository_id,
                    snapshot_id=snapshot_id,
                    base_sha=BASE_SHA,
                    head_sha=HEAD_SHA,
                    workflow_version="review-workflow-1",
                    policy_version="phase0-policy-1",
                    status="queued",
                    budget_json={"timeout_seconds": 60},
                )
            )
        connection.execute(
            insert(artifacts).values(
                id=artifact_id,
                tenant_id=tenant_id,
                kind="tool_output",
                content_hash=HASH,
                uri=f"artifact://{artifact_id}",
                media_type="application/json",
                size_bytes=12,
                sensitivity="internal",
            )
        )
        connection.execute(
            insert(issues).values(
                id=issue_id,
                tenant_id=tenant_id,
                task_id=task_a,
                repository_id=repository_id,
                fingerprint=HASH,
                category="correctness",
                severity="medium",
                confidence=0.9,
                novelty="introduced",
                status="grounded",
                location_json={"path": "src/example.py", "start_line": 1, "end_line": 1},
                claim="Fixture claim",
                impact="Fixture impact",
            )
        )
    return Seed(tenant_id, task_a, task_b, artifact_id, issue_id)


def _insert_candidate(engine: Engine, seed: Seed) -> UUID:
    candidate_id = uuid4()
    with engine.begin() as connection:
        connection.execute(
            insert(patch_candidates).values(
                id=candidate_id,
                tenant_id=seed.tenant_id,
                task_id=seed.task_a,
                issue_id=seed.issue_id,
                base_sha=BASE_SHA,
                diff_artifact_id=seed.artifact_id,
                generator_json={"name": "fixture"},
                risk_json={"flags": []},
                status="proposed",
            )
        )
    return candidate_id


def _insert_verification(engine: Engine, seed: Seed, candidate_id: UUID) -> UUID:
    verification_id = uuid4()
    with engine.begin() as connection:
        connection.execute(
            insert(verification_runs).values(
                id=verification_id,
                tenant_id=seed.tenant_id,
                task_id=seed.task_a,
                candidate_id=candidate_id,
                base_sha=BASE_SHA,
                environment_digest=HASH,
                baseline_artifact_id=seed.artifact_id,
                result_artifact_id=seed.artifact_id,
                hard_gate_passed=True,
                decision="pass",
                started_at="2026-06-20T08:00:00Z",
            )
        )
    return verification_id


def test_closed_database_enums_reject_unknown_values(migrated_engine: Engine) -> None:
    seed = _seed(migrated_engine)
    with pytest.raises(IntegrityError):
        with migrated_engine.begin() as connection:
            connection.execute(
                insert(patch_candidates).values(
                    id=uuid4(),
                    tenant_id=seed.tenant_id,
                    task_id=seed.task_a,
                    issue_id=seed.issue_id,
                    base_sha=BASE_SHA,
                    diff_artifact_id=seed.artifact_id,
                    generator_json={},
                    risk_json={},
                    status="free_form_status",
                )
            )


def test_evidence_and_patch_cannot_cross_task_boundary(migrated_engine: Engine) -> None:
    seed = _seed(migrated_engine)
    with pytest.raises(IntegrityError):
        with migrated_engine.begin() as connection:
            connection.execute(
                insert(evidence_links).values(
                    id=uuid4(),
                    tenant_id=seed.tenant_id,
                    task_id=seed.task_b,
                    issue_id=seed.issue_id,
                    artifact_id=seed.artifact_id,
                    evidence_kind="code",
                    strength=0.8,
                )
            )
    with pytest.raises(IntegrityError):
        with migrated_engine.begin() as connection:
            connection.execute(
                insert(patch_candidates).values(
                    id=uuid4(),
                    tenant_id=seed.tenant_id,
                    task_id=seed.task_b,
                    issue_id=seed.issue_id,
                    base_sha=BASE_SHA,
                    diff_artifact_id=seed.artifact_id,
                    generator_json={},
                    risk_json={},
                    status="proposed",
                )
            )


def test_verification_must_match_candidate_base_sha(migrated_engine: Engine) -> None:
    seed = _seed(migrated_engine)
    candidate_id = _insert_candidate(migrated_engine, seed)
    with pytest.raises(IntegrityError):
        with migrated_engine.begin() as connection:
            connection.execute(
                insert(verification_runs).values(
                    id=uuid4(),
                    tenant_id=seed.tenant_id,
                    task_id=seed.task_a,
                    candidate_id=candidate_id,
                    base_sha="d" * 40,
                    environment_digest=HASH,
                    baseline_artifact_id=seed.artifact_id,
                    result_artifact_id=seed.artifact_id,
                    hard_gate_passed=False,
                    decision="fail",
                    started_at="2026-06-20T08:00:00Z",
                )
            )


def test_policy_verification_links_cannot_cross_task_boundary(migrated_engine: Engine) -> None:
    seed = _seed(migrated_engine)
    candidate_id = _insert_candidate(migrated_engine, seed)
    verification_id = _insert_verification(migrated_engine, seed, candidate_id)
    policy_id = uuid4()
    with migrated_engine.begin() as connection:
        connection.execute(
            insert(policy_decisions).values(
                id=policy_id,
                tenant_id=seed.tenant_id,
                task_id=seed.task_b,
                decision="deny",
                policy_version="phase0-policy-1",
                reasons_json=["fixture"],
            )
        )
    with pytest.raises(IntegrityError):
        with migrated_engine.begin() as connection:
            connection.execute(
                insert(policy_decision_verifications).values(
                    tenant_id=seed.tenant_id,
                    task_id=seed.task_b,
                    policy_decision_id=policy_id,
                    verification_id=verification_id,
                )
            )


def test_candidate_delete_cannot_destroy_verification_provenance(
    migrated_engine: Engine,
) -> None:
    seed = _seed(migrated_engine)
    candidate_id = _insert_candidate(migrated_engine, seed)
    verification_id = _insert_verification(migrated_engine, seed, candidate_id)

    with pytest.raises(IntegrityError):
        with migrated_engine.begin() as connection:
            connection.execute(
                delete(patch_candidates).where(
                    patch_candidates.c.tenant_id == seed.tenant_id,
                    patch_candidates.c.id == candidate_id,
                )
            )

    with migrated_engine.connect() as connection:
        remaining = connection.scalar(
            select(verification_runs.c.id).where(
                verification_runs.c.tenant_id == seed.tenant_id,
                verification_runs.c.id == verification_id,
            )
        )
    assert remaining == verification_id
