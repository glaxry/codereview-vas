"""SQLAlchemy metadata for the Phase 0 PostgreSQL schema."""

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID

NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}
metadata = MetaData(naming_convention=NAMING_CONVENTION)

tenants = Table(
    "tenants",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("name", String(256), nullable=False, unique=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
)

repositories = Table(
    "repositories",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column(
        "tenant_id",
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="RESTRICT"),
        nullable=False,
    ),
    Column("clone_url", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    UniqueConstraint("tenant_id", "id", name="uq_repositories_tenant_id_id"),
)

repository_snapshots = Table(
    "repository_snapshots",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("repository_id", UUID(as_uuid=True), nullable=False),
    Column("base_sha", String(64), nullable=False),
    Column("head_sha", String(64), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id"],
        ["repositories.tenant_id", "repositories.id"],
        ondelete="RESTRICT",
    ),
    UniqueConstraint("tenant_id", "id", name="uq_repository_snapshots_tenant_id_id"),
    CheckConstraint("base_sha ~ '^[0-9a-f]{40}([0-9a-f]{24})?$'", name="base_sha_format"),
    CheckConstraint("head_sha ~ '^[0-9a-f]{40}([0-9a-f]{24})?$'", name="head_sha_format"),
)

review_tasks = Table(
    "review_tasks",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("repository_id", UUID(as_uuid=True), nullable=False),
    Column("snapshot_id", UUID(as_uuid=True), nullable=False),
    Column("base_sha", String(64), nullable=False),
    Column("head_sha", String(64), nullable=False),
    Column("workflow_version", String(128), nullable=False),
    Column("policy_version", String(128), nullable=False),
    Column("status", String(32), nullable=False),
    Column("budget_json", JSONB, nullable=False),
    Column("version", BigInteger, nullable=False, server_default=text("0")),
    Column("last_event_id", UUID(as_uuid=True), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    Column("completed_at", DateTime(timezone=True), nullable=True),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id"],
        ["repositories.tenant_id", "repositories.id"],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "snapshot_id"],
        ["repository_snapshots.tenant_id", "repository_snapshots.id"],
        ondelete="RESTRICT",
    ),
    UniqueConstraint("tenant_id", "id", name="uq_review_tasks_tenant_id_id"),
    CheckConstraint(
        "status IN ('queued','running','waiting_approval','completed','failed','cancelled')",
        name="status_values",
    ),
    CheckConstraint("base_sha ~ '^[0-9a-f]{40}([0-9a-f]{24})?$'", name="base_sha_format"),
    CheckConstraint("head_sha ~ '^[0-9a-f]{40}([0-9a-f]{24})?$'", name="head_sha_format"),
)

artifacts = Table(
    "artifacts",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column(
        "tenant_id",
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="RESTRICT"),
        nullable=False,
    ),
    Column("kind", String(64), nullable=False),
    Column("content_hash", String(71), nullable=False),
    Column("uri", Text, nullable=False),
    Column("media_type", String(255), nullable=False),
    Column("size_bytes", BigInteger, nullable=False),
    Column("sensitivity", String(32), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    UniqueConstraint("tenant_id", "content_hash", name="uq_artifacts_tenant_id_content_hash"),
    UniqueConstraint("tenant_id", "id", name="uq_artifacts_tenant_id_id"),
    CheckConstraint("content_hash ~ '^sha256:[0-9a-f]{64}$'", name="content_hash_format"),
    CheckConstraint("size_bytes >= 0", name="size_bytes_nonnegative"),
    CheckConstraint(
        "kind IN ('code_snapshot','context_pack','tool_output','patch','verification','report')",
        name="kind_values",
    ),
    CheckConstraint(
        "sensitivity IN ('public','internal','confidential','secret')",
        name="sensitivity_values",
    ),
)

task_events = Table(
    "task_events",
    metadata,
    Column("event_id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("task_id", UUID(as_uuid=True), nullable=False),
    Column("sequence", BigInteger, nullable=False),
    Column("event_type", String(255), nullable=False),
    Column("wire_major", Integer, nullable=False),
    Column("schema_artifact_version", String(64), nullable=False),
    Column("producer_json", JSONB, nullable=False),
    Column("correlation_id", UUID(as_uuid=True), nullable=False),
    Column("causation_id", UUID(as_uuid=True), nullable=False),
    Column("artifact_refs_json", JSONB, nullable=False, server_default=text("'[]'::jsonb")),
    Column("payload_json", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    ForeignKeyConstraint(
        ["tenant_id", "task_id"],
        ["review_tasks.tenant_id", "review_tasks.id"],
        ondelete="RESTRICT",
    ),
    UniqueConstraint("tenant_id", "task_id", "sequence", name="uq_task_events_task_sequence"),
    UniqueConstraint("tenant_id", "event_id", name="uq_task_events_tenant_event"),
    CheckConstraint("sequence >= 1", name="sequence_positive"),
    CheckConstraint("wire_major >= 1", name="wire_major_positive"),
)
Index("ix_task_events_task_sequence", task_events.c.task_id, task_events.c.sequence)
Index("ix_task_events_created_at", task_events.c.created_at)

event_outbox = Table(
    "event_outbox",
    metadata,
    Column("id", BigInteger, primary_key=True, autoincrement=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("task_id", UUID(as_uuid=True), nullable=False),
    Column("event_id", UUID(as_uuid=True), nullable=False),
    Column("event_type", String(255), nullable=False),
    Column("payload_json", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    Column("published_at", DateTime(timezone=True), nullable=True),
    ForeignKeyConstraint(
        ["tenant_id", "event_id"],
        ["task_events.tenant_id", "task_events.event_id"],
        ondelete="CASCADE",
    ),
    UniqueConstraint("event_id", name="uq_event_outbox_event_id"),
)
Index(
    "ix_event_outbox_unpublished",
    event_outbox.c.created_at,
    postgresql_where=event_outbox.c.published_at.is_(None),
)

issues = Table(
    "issues",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("task_id", UUID(as_uuid=True), nullable=False),
    Column("repository_id", UUID(as_uuid=True), nullable=False),
    Column("fingerprint", String(71), nullable=False),
    Column("category", String(32), nullable=False),
    Column("severity", String(16), nullable=False),
    Column("confidence", Numeric(5, 4), nullable=False),
    Column("novelty", String(32), nullable=False),
    Column("status", String(32), nullable=False),
    Column("location_json", JSONB, nullable=False),
    Column("claim", Text, nullable=False),
    Column("impact", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    ForeignKeyConstraint(
        ["tenant_id", "task_id"],
        ["review_tasks.tenant_id", "review_tasks.id"],
        ondelete="CASCADE",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id"],
        ["repositories.tenant_id", "repositories.id"],
        ondelete="RESTRICT",
    ),
    UniqueConstraint("tenant_id", "task_id", "fingerprint", name="uq_issues_task_fingerprint"),
    UniqueConstraint("tenant_id", "id", name="uq_issues_tenant_id_id"),
    UniqueConstraint("tenant_id", "task_id", "id", name="uq_issues_tenant_task_id"),
    CheckConstraint("confidence >= 0 AND confidence <= 1", name="confidence_range"),
    CheckConstraint(
        "category IN ('correctness','security','performance','concurrency','reliability',"
        "'maintainability')",
        name="category_values",
    ),
    CheckConstraint(
        "severity IN ('critical','high','medium','low','info')",
        name="severity_values",
    ),
    CheckConstraint(
        "novelty IN ('introduced','pre_existing','unknown')",
        name="novelty_values",
    ),
    CheckConstraint(
        "status IN ('hypothesis','grounded','accepted','rejected','fixed','human_review')",
        name="status_values",
    ),
)
Index("ix_issues_history", issues.c.tenant_id, issues.c.repository_id, issues.c.fingerprint)

evidence_links = Table(
    "evidence_links",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("task_id", UUID(as_uuid=True), nullable=False),
    Column("issue_id", UUID(as_uuid=True), nullable=False),
    Column("artifact_id", UUID(as_uuid=True), nullable=False),
    Column("evidence_kind", String(64), nullable=False),
    Column("strength", Numeric(5, 4), nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "task_id", "issue_id"],
        ["issues.tenant_id", "issues.task_id", "issues.id"],
        ondelete="CASCADE",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "artifact_id"],
        ["artifacts.tenant_id", "artifacts.id"],
        ondelete="RESTRICT",
    ),
    UniqueConstraint("tenant_id", "id", name="uq_evidence_links_tenant_id_id"),
    CheckConstraint("strength >= 0 AND strength <= 1", name="strength_range"),
    CheckConstraint(
        "evidence_kind IN ('code','symbol','static_analysis','test_failure','runtime',"
        "'advisory','human_confirmation')",
        name="evidence_kind_values",
    ),
)

patch_candidates = Table(
    "patch_candidates",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("task_id", UUID(as_uuid=True), nullable=False),
    Column("issue_id", UUID(as_uuid=True), nullable=False),
    Column("base_sha", String(64), nullable=False),
    Column("diff_artifact_id", UUID(as_uuid=True), nullable=False),
    Column("generator_json", JSONB, nullable=False),
    Column("risk_json", JSONB, nullable=False),
    Column("rank_score", Numeric(8, 6), nullable=True),
    Column("status", String(32), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    ForeignKeyConstraint(
        ["tenant_id", "task_id"],
        ["review_tasks.tenant_id", "review_tasks.id"],
        ondelete="CASCADE",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "task_id", "issue_id"],
        ["issues.tenant_id", "issues.task_id", "issues.id"],
        ondelete="CASCADE",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "diff_artifact_id"],
        ["artifacts.tenant_id", "artifacts.id"],
        ondelete="RESTRICT",
    ),
    UniqueConstraint("tenant_id", "id", name="uq_patch_candidates_tenant_id_id"),
    UniqueConstraint(
        "tenant_id",
        "task_id",
        "id",
        name="uq_patch_candidates_tenant_task_id",
    ),
    UniqueConstraint(
        "tenant_id",
        "task_id",
        "id",
        "base_sha",
        name="uq_patch_candidates_tenant_task_id_base_sha",
    ),
    CheckConstraint("base_sha ~ '^[0-9a-f]{40}([0-9a-f]{24})?$'", name="base_sha_format"),
    CheckConstraint(
        "status IN ('proposed','verification_pending','verified','rejected','superseded')",
        name="status_values",
    ),
    CheckConstraint("rank_score IS NULL OR (rank_score >= 0 AND rank_score <= 1)", name="rank"),
)

verification_runs = Table(
    "verification_runs",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("task_id", UUID(as_uuid=True), nullable=False),
    Column("candidate_id", UUID(as_uuid=True), nullable=False),
    Column("base_sha", String(64), nullable=False),
    Column("environment_digest", String(71), nullable=False),
    Column("baseline_artifact_id", UUID(as_uuid=True), nullable=False),
    Column("result_artifact_id", UUID(as_uuid=True), nullable=False),
    Column("hard_gate_passed", Boolean, nullable=False),
    Column("decision", String(32), nullable=False),
    Column("started_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True), nullable=True),
    ForeignKeyConstraint(
        ["tenant_id", "task_id", "candidate_id", "base_sha"],
        [
            "patch_candidates.tenant_id",
            "patch_candidates.task_id",
            "patch_candidates.id",
            "patch_candidates.base_sha",
        ],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "baseline_artifact_id"],
        ["artifacts.tenant_id", "artifacts.id"],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "result_artifact_id"],
        ["artifacts.tenant_id", "artifacts.id"],
        ondelete="RESTRICT",
    ),
    UniqueConstraint("tenant_id", "id", name="uq_verification_runs_tenant_id_id"),
    UniqueConstraint("tenant_id", "task_id", "id", name="uq_verification_runs_tenant_task_id"),
    CheckConstraint(
        "environment_digest ~ '^sha256:[0-9a-f]{64}$'",
        name="environment_digest_format",
    ),
    CheckConstraint(
        "decision IN ('pass','fail','human_review','budget_exhausted')",
        name="decision_values",
    ),
)
Index(
    "ix_verification_runs_candidate_started",
    verification_runs.c.candidate_id,
    verification_runs.c.started_at.desc(),
)

policy_decisions = Table(
    "policy_decisions",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("task_id", UUID(as_uuid=True), nullable=False),
    Column("decision", String(32), nullable=False),
    Column("policy_version", String(128), nullable=False),
    Column("reasons_json", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False, server_default=text("now()")),
    ForeignKeyConstraint(
        ["tenant_id", "task_id"],
        ["review_tasks.tenant_id", "review_tasks.id"],
        ondelete="CASCADE",
    ),
    UniqueConstraint("tenant_id", "id", name="uq_policy_decisions_tenant_id_id"),
    UniqueConstraint("tenant_id", "task_id", "id", name="uq_policy_decisions_tenant_task_id"),
    CheckConstraint(
        "decision IN ('allow','deny','require_approval')",
        name="decision_values",
    ),
)

policy_decision_verifications = Table(
    "policy_decision_verifications",
    metadata,
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("task_id", UUID(as_uuid=True), nullable=False),
    Column("policy_decision_id", UUID(as_uuid=True), primary_key=True),
    Column("verification_id", UUID(as_uuid=True), primary_key=True),
    ForeignKeyConstraint(
        ["tenant_id", "task_id", "policy_decision_id"],
        ["policy_decisions.tenant_id", "policy_decisions.task_id", "policy_decisions.id"],
        ondelete="CASCADE",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "task_id", "verification_id"],
        ["verification_runs.tenant_id", "verification_runs.task_id", "verification_runs.id"],
        ondelete="RESTRICT",
    ),
)

memories = Table(
    "memories",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("repository_id", UUID(as_uuid=True), nullable=False),
    Column("memory_type", String(32), nullable=False),
    Column("fact_kind", String(64), nullable=True),
    Column("task_id", UUID(as_uuid=True), nullable=True),
    Column("issue_id", UUID(as_uuid=True), nullable=True),
    Column("verification_id", UUID(as_uuid=True), nullable=True),
    Column("policy_key", String(128), nullable=True),
    Column("policy_version", String(64), nullable=True),
    Column("approved_by", String(256), nullable=True),
    Column("branch_scope", String(255), nullable=False),
    Column("valid_from_commit", String(64), nullable=False),
    Column("valid_to_commit", String(64), nullable=True),
    Column("statement", Text, nullable=False),
    Column("verification_status", String(32), nullable=False),
    Column("verification_method", String(32), nullable=False),
    Column("source_kind", String(32), nullable=False),
    Column("verifier_identity", String(256), nullable=False),
    Column("verified_at", DateTime(timezone=True), nullable=False),
    Column("confidence", Numeric(5, 4), nullable=False),
    Column("freshness", String(32), nullable=False),
    Column("created_by", String(256), nullable=False),
    Column("schema_version", Integer, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("invalidated_at", DateTime(timezone=True), nullable=True),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id"],
        ["repositories.tenant_id", "repositories.id"],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "task_id"],
        ["review_tasks.tenant_id", "review_tasks.id"],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "task_id", "issue_id"],
        ["issues.tenant_id", "issues.task_id", "issues.id"],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "task_id", "verification_id"],
        ["verification_runs.tenant_id", "verification_runs.task_id", "verification_runs.id"],
        ondelete="RESTRICT",
    ),
    UniqueConstraint("tenant_id", "id", name="uq_memories_tenant_id_id"),
    UniqueConstraint("tenant_id", "repository_id", "id", name="uq_memories_tenant_repository_id"),
    CheckConstraint(
        "memory_type IN ('semantic_fact','episodic_case','procedural_policy')",
        name="memory_type_values",
    ),
    CheckConstraint(
        "(memory_type = 'semantic_fact' AND fact_kind IS NOT NULL "
        "AND task_id IS NULL AND issue_id IS NULL AND verification_id IS NULL "
        "AND policy_key IS NULL AND policy_version IS NULL AND approved_by IS NULL) OR "
        "(memory_type = 'episodic_case' AND fact_kind IS NULL "
        "AND task_id IS NOT NULL AND issue_id IS NOT NULL AND verification_id IS NOT NULL "
        "AND policy_key IS NULL AND policy_version IS NULL AND approved_by IS NULL "
        "AND verification_method = 'fail_to_pass') OR "
        "(memory_type = 'procedural_policy' AND fact_kind IS NULL "
        "AND task_id IS NULL AND issue_id IS NULL AND verification_id IS NULL "
        "AND policy_key IS NOT NULL AND policy_version IS NOT NULL AND approved_by IS NOT NULL "
        "AND verification_method = 'human_confirmation')",
        name="typed_payload_complete",
    ),
    CheckConstraint("verification_status = 'verified'", name="verified_only"),
    CheckConstraint(
        "verification_method IN "
        "('deterministic_tool','fail_to_pass','human_confirmation','repeated_procedure')",
        name="verification_method_values",
    ),
    CheckConstraint(
        "source_kind IN ('tool_fact','fail_to_pass_case','human_confirmation',"
        "'repeated_procedure')",
        name="source_kind_values",
    ),
    CheckConstraint(
        "freshness IN ('current','needs_revalidation','stale','conflicted')",
        name="freshness_values",
    ),
    CheckConstraint("confidence >= 0 AND confidence <= 1", name="confidence_range"),
    CheckConstraint("schema_version >= 1", name="schema_version_positive"),
    CheckConstraint("length(statement) BETWEEN 1 AND 8192", name="statement_length"),
    CheckConstraint(
        "valid_from_commit ~ '^[0-9a-f]{40}([0-9a-f]{24})?$'",
        name="valid_from_commit_format",
    ),
    CheckConstraint(
        "valid_to_commit IS NULL OR valid_to_commit ~ '^[0-9a-f]{40}([0-9a-f]{24})?$'",
        name="valid_to_commit_format",
    ),
)
Index(
    "ix_memories_retrieval",
    memories.c.tenant_id,
    memories.c.repository_id,
    memories.c.branch_scope,
    memories.c.freshness,
)

memory_subjects = Table(
    "memory_subjects",
    metadata,
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("repository_id", UUID(as_uuid=True), nullable=False),
    Column("memory_id", UUID(as_uuid=True), primary_key=True),
    Column("subject_fingerprint", String(1024), primary_key=True),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id", "memory_id"],
        ["memories.tenant_id", "memories.repository_id", "memories.id"],
        ondelete="RESTRICT",
    ),
)
Index(
    "ix_memory_subjects_lookup",
    memory_subjects.c.tenant_id,
    memory_subjects.c.repository_id,
    memory_subjects.c.subject_fingerprint,
)

memory_sources = Table(
    "memory_sources",
    metadata,
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("repository_id", UUID(as_uuid=True), nullable=False),
    Column("memory_id", UUID(as_uuid=True), primary_key=True),
    Column("artifact_id", UUID(as_uuid=True), primary_key=True),
    Column("source_role", String(32), nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id", "memory_id"],
        ["memories.tenant_id", "memories.repository_id", "memories.id"],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "artifact_id"],
        ["artifacts.tenant_id", "artifacts.id"],
        ondelete="RESTRICT",
    ),
    CheckConstraint("source_role IN ('source','verification')", name="source_role_values"),
)

memory_conflict_sets = Table(
    "memory_conflict_sets",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("repository_id", UUID(as_uuid=True), nullable=False),
    Column("subject_fingerprint", String(1024), nullable=False),
    Column("status", String(16), nullable=False),
    Column("resolution_memory_id", UUID(as_uuid=True), nullable=True),
    Column("resolution_actor", String(256), nullable=True),
    Column("resolution_reason", Text, nullable=True),
    Column("resolution_source_artifact_id", UUID(as_uuid=True), nullable=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("resolved_at", DateTime(timezone=True), nullable=True),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id"],
        ["repositories.tenant_id", "repositories.id"],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id", "resolution_memory_id"],
        ["memories.tenant_id", "memories.repository_id", "memories.id"],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "resolution_source_artifact_id"],
        ["artifacts.tenant_id", "artifacts.id"],
        ondelete="RESTRICT",
    ),
    UniqueConstraint("tenant_id", "id", name="uq_memory_conflict_sets_tenant_id_id"),
    UniqueConstraint(
        "tenant_id",
        "repository_id",
        "id",
        name="uq_memory_conflict_sets_tenant_repository_id",
    ),
    CheckConstraint("status IN ('open','resolved')", name="status_values"),
    CheckConstraint(
        "(status = 'open' AND resolution_memory_id IS NULL AND resolved_at IS NULL "
        "AND resolution_actor IS NULL AND resolution_reason IS NULL "
        "AND resolution_source_artifact_id IS NULL) OR "
        "(status = 'resolved' AND resolution_memory_id IS NOT NULL AND resolved_at IS NOT NULL "
        "AND resolution_actor IS NOT NULL AND resolution_reason IS NOT NULL "
        "AND resolution_source_artifact_id IS NOT NULL)",
        name="resolution_complete",
    ),
)

memory_conflict_members = Table(
    "memory_conflict_members",
    metadata,
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("repository_id", UUID(as_uuid=True), nullable=False),
    Column("conflict_set_id", UUID(as_uuid=True), primary_key=True),
    Column("memory_id", UUID(as_uuid=True), primary_key=True),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id", "conflict_set_id"],
        [
            "memory_conflict_sets.tenant_id",
            "memory_conflict_sets.repository_id",
            "memory_conflict_sets.id",
        ],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id", "memory_id"],
        ["memories.tenant_id", "memories.repository_id", "memories.id"],
        ondelete="RESTRICT",
    ),
)

memory_supersedes = Table(
    "memory_supersedes",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("repository_id", UUID(as_uuid=True), nullable=False),
    Column("superseding_memory_id", UUID(as_uuid=True), nullable=False),
    Column("superseded_memory_id", UUID(as_uuid=True), nullable=False),
    Column("actor_identity", String(256), nullable=False),
    Column("reason", Text, nullable=False),
    Column("source_artifact_id", UUID(as_uuid=True), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id", "superseding_memory_id"],
        ["memories.tenant_id", "memories.repository_id", "memories.id"],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id", "superseded_memory_id"],
        ["memories.tenant_id", "memories.repository_id", "memories.id"],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "source_artifact_id"],
        ["artifacts.tenant_id", "artifacts.id"],
        ondelete="RESTRICT",
    ),
    UniqueConstraint(
        "tenant_id",
        "repository_id",
        "superseding_memory_id",
        "superseded_memory_id",
        name="uq_memory_supersedes_edge",
    ),
    CheckConstraint("superseding_memory_id <> superseded_memory_id", name="not_self"),
)

code_index_versions = Table(
    "code_index_versions",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("repository_id", UUID(as_uuid=True), nullable=False),
    Column("commit_sha", String(64), nullable=False),
    Column("parser_version", String(64), nullable=False),
    Column("indexer_version", String(64), nullable=False),
    Column("content_hash", String(71), nullable=False),
    Column("artifact_id", UUID(as_uuid=True), nullable=False),
    Column("status", String(16), nullable=False),
    Column("quality_score", Numeric(5, 4), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("activated_at", DateTime(timezone=True), nullable=True),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id"],
        ["repositories.tenant_id", "repositories.id"],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "artifact_id"],
        ["artifacts.tenant_id", "artifacts.id"],
        ondelete="RESTRICT",
    ),
    UniqueConstraint("tenant_id", "id", name="uq_code_index_versions_tenant_id_id"),
    UniqueConstraint(
        "tenant_id", "repository_id", "id", name="uq_code_index_versions_repository_id"
    ),
    CheckConstraint(
        "status IN ('building','ready','active','failed','retired')", name="status_values"
    ),
    CheckConstraint("quality_score >= 0 AND quality_score <= 1", name="quality_score_range"),
    CheckConstraint("commit_sha ~ '^[0-9a-f]{40}([0-9a-f]{24})?$'", name="commit_sha_format"),
    CheckConstraint("content_hash ~ '^sha256:[0-9a-f]{64}$'", name="content_hash_format"),
)
Index(
    "ix_code_index_versions_active",
    code_index_versions.c.tenant_id,
    code_index_versions.c.repository_id,
    code_index_versions.c.status,
)

code_index_shards = Table(
    "code_index_shards",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("repository_id", UUID(as_uuid=True), nullable=False),
    Column("index_version_id", UUID(as_uuid=True), nullable=False),
    Column("path", String(4096), nullable=False),
    Column("content_hash", String(71), nullable=False),
    Column("parser_version", String(64), nullable=False),
    Column("artifact_id", UUID(as_uuid=True), nullable=False),
    Column("symbol_count", Integer, nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id", "index_version_id"],
        [
            "code_index_versions.tenant_id",
            "code_index_versions.repository_id",
            "code_index_versions.id",
        ],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "artifact_id"], ["artifacts.tenant_id", "artifacts.id"], ondelete="RESTRICT"
    ),
    UniqueConstraint(
        "tenant_id", "repository_id", "index_version_id", "path", name="uq_code_index_shards_path"
    ),
    CheckConstraint("symbol_count >= 0", name="symbol_count_nonnegative"),
    CheckConstraint("content_hash ~ '^sha256:[0-9a-f]{64}$'", name="content_hash_format"),
)

code_index_edges = Table(
    "code_index_edges",
    metadata,
    Column("id", UUID(as_uuid=True), primary_key=True),
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("repository_id", UUID(as_uuid=True), nullable=False),
    Column("index_version_id", UUID(as_uuid=True), nullable=False),
    Column("source_symbol", String(1024), nullable=False),
    Column("target_symbol", String(1024), nullable=True),
    Column("unresolved_expression", String(1024), nullable=True),
    Column("resolution_method", String(32), nullable=False),
    Column("confidence", Numeric(5, 4), nullable=False),
    Column("source_path", String(4096), nullable=False),
    Column("source_line", Integer, nullable=False),
    Column("indexer_version", String(64), nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id", "index_version_id"],
        [
            "code_index_versions.tenant_id",
            "code_index_versions.repository_id",
            "code_index_versions.id",
        ],
        ondelete="RESTRICT",
    ),
    CheckConstraint("confidence >= 0 AND confidence <= 1", name="confidence_range"),
    CheckConstraint("source_line >= 1", name="source_line_positive"),
    CheckConstraint(
        "(target_symbol IS NOT NULL) <> (unresolved_expression IS NOT NULL)", name="one_target"
    ),
    CheckConstraint(
        "resolution_method IN ('python_ast','tree_sitter','lexical','unresolved')",
        name="resolution_method_values",
    ),
)

task_memory_usages = Table(
    "task_memory_usages",
    metadata,
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("task_id", UUID(as_uuid=True), primary_key=True),
    Column("memory_id", UUID(as_uuid=True), primary_key=True),
    Column("selection_artifact_id", UUID(as_uuid=True), nullable=False),
    Column("used_at", DateTime(timezone=True), nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "task_id"], ["review_tasks.tenant_id", "review_tasks.id"], ondelete="RESTRICT"
    ),
    ForeignKeyConstraint(
        ["tenant_id", "memory_id"], ["memories.tenant_id", "memories.id"], ondelete="RESTRICT"
    ),
    ForeignKeyConstraint(
        ["tenant_id", "selection_artifact_id"],
        ["artifacts.tenant_id", "artifacts.id"],
        ondelete="RESTRICT",
    ),
)

task_index_usages = Table(
    "task_index_usages",
    metadata,
    Column("tenant_id", UUID(as_uuid=True), nullable=False),
    Column("task_id", UUID(as_uuid=True), primary_key=True),
    Column("repository_id", UUID(as_uuid=True), nullable=False),
    Column("index_version_id", UUID(as_uuid=True), primary_key=True),
    Column("index_artifact_id", UUID(as_uuid=True), nullable=False),
    Column("used_at", DateTime(timezone=True), nullable=False),
    ForeignKeyConstraint(
        ["tenant_id", "task_id"], ["review_tasks.tenant_id", "review_tasks.id"], ondelete="RESTRICT"
    ),
    ForeignKeyConstraint(
        ["tenant_id", "repository_id", "index_version_id"],
        [
            "code_index_versions.tenant_id",
            "code_index_versions.repository_id",
            "code_index_versions.id",
        ],
        ondelete="RESTRICT",
    ),
    ForeignKeyConstraint(
        ["tenant_id", "index_artifact_id"],
        ["artifacts.tenant_id", "artifacts.id"],
        ondelete="RESTRICT",
    ),
)

TENANT_OWNED_TABLES = tuple(
    table for table in metadata.sorted_tables if table.name != "tenants" and "tenant_id" in table.c
)
