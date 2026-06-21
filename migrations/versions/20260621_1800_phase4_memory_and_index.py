"""Add verified memory, conflict provenance and rebuildable code indexes.

Revision ID: 20260621_1800
Revises: 20260621_1200

This is an expand-only migration. It adds empty tables and indexes, performs no
backfill and does not rewrite existing rows. All provenance foreign keys are
restrictive. Downgrade removes only Phase 4 data and must not be used in
production without an export of the new tables.
"""

# ruff: noqa: E501

from collections.abc import Sequence

from alembic import op

revision: str = "20260621_1800"
down_revision: str | None = "20260621_1200"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

UPGRADE_SQL = r"""
CREATE TABLE memories (
    id UUID CONSTRAINT pk_memories PRIMARY KEY,
    tenant_id UUID NOT NULL,
    repository_id UUID NOT NULL,
    memory_type VARCHAR(32) NOT NULL,
    fact_kind VARCHAR(64),
    task_id UUID,
    issue_id UUID,
    verification_id UUID,
    policy_key VARCHAR(128),
    policy_version VARCHAR(64),
    approved_by VARCHAR(256),
    branch_scope VARCHAR(255) NOT NULL,
    valid_from_commit VARCHAR(64) NOT NULL,
    valid_to_commit VARCHAR(64),
    statement TEXT NOT NULL,
    verification_status VARCHAR(32) NOT NULL,
    verification_method VARCHAR(32) NOT NULL,
    source_kind VARCHAR(32) NOT NULL,
    verifier_identity VARCHAR(256) NOT NULL,
    verified_at TIMESTAMPTZ NOT NULL,
    confidence NUMERIC(5,4) NOT NULL,
    freshness VARCHAR(32) NOT NULL,
    created_by VARCHAR(256) NOT NULL,
    schema_version INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    invalidated_at TIMESTAMPTZ,
    CONSTRAINT fk_memories_tenant_id_repository_id_repositories
        FOREIGN KEY (tenant_id, repository_id)
        REFERENCES repositories(tenant_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_memories_tenant_id_task_id_review_tasks
        FOREIGN KEY (tenant_id, task_id)
        REFERENCES review_tasks(tenant_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_memories_tenant_id_task_id_issue_id_issues
        FOREIGN KEY (tenant_id, task_id, issue_id)
        REFERENCES issues(tenant_id, task_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_memories_tenant_id_task_id_verification_id_verification_runs
        FOREIGN KEY (tenant_id, task_id, verification_id)
        REFERENCES verification_runs(tenant_id, task_id, id) ON DELETE RESTRICT,
    CONSTRAINT uq_memories_tenant_id_id UNIQUE (tenant_id, id),
    CONSTRAINT uq_memories_tenant_repository_id UNIQUE (tenant_id, repository_id, id),
    CONSTRAINT ck_memories_memory_type_values CHECK (
        memory_type IN ('semantic_fact','episodic_case','procedural_policy')
    ),
    CONSTRAINT ck_memories_typed_payload_complete CHECK (
        (memory_type = 'semantic_fact' AND fact_kind IS NOT NULL
         AND task_id IS NULL AND issue_id IS NULL AND verification_id IS NULL
         AND policy_key IS NULL AND policy_version IS NULL AND approved_by IS NULL)
        OR
        (memory_type = 'episodic_case' AND fact_kind IS NULL
         AND task_id IS NOT NULL AND issue_id IS NOT NULL AND verification_id IS NOT NULL
         AND policy_key IS NULL AND policy_version IS NULL AND approved_by IS NULL
         AND verification_method = 'fail_to_pass')
        OR
        (memory_type = 'procedural_policy' AND fact_kind IS NULL
         AND task_id IS NULL AND issue_id IS NULL AND verification_id IS NULL
         AND policy_key IS NOT NULL AND policy_version IS NOT NULL AND approved_by IS NOT NULL
         AND verification_method = 'human_confirmation')
    ),
    CONSTRAINT ck_memories_verified_only CHECK (verification_status = 'verified'),
    CONSTRAINT ck_memories_verification_method_values CHECK (
        verification_method IN
        ('deterministic_tool','fail_to_pass','human_confirmation','repeated_procedure')
    ),
    CONSTRAINT ck_memories_source_kind_values CHECK (
        source_kind IN ('tool_fact','fail_to_pass_case','human_confirmation','repeated_procedure')
    ),
    CONSTRAINT ck_memories_freshness_values CHECK (
        freshness IN ('current','needs_revalidation','stale','conflicted')
    ),
    CONSTRAINT ck_memories_confidence_range CHECK (confidence >= 0 AND confidence <= 1),
    CONSTRAINT ck_memories_schema_version_positive CHECK (schema_version >= 1),
    CONSTRAINT ck_memories_statement_length CHECK (length(statement) BETWEEN 1 AND 8192),
    CONSTRAINT ck_memories_valid_from_commit_format CHECK (
        valid_from_commit ~ '^[0-9a-f]{40}([0-9a-f]{24})?$'
    ),
    CONSTRAINT ck_memories_valid_to_commit_format CHECK (
        valid_to_commit IS NULL OR valid_to_commit ~ '^[0-9a-f]{40}([0-9a-f]{24})?$'
    )
);
CREATE INDEX ix_memories_retrieval
    ON memories(tenant_id, repository_id, branch_scope, freshness);

CREATE TABLE memory_subjects (
    tenant_id UUID NOT NULL,
    repository_id UUID NOT NULL,
    memory_id UUID NOT NULL,
    subject_fingerprint VARCHAR(1024) NOT NULL,
    CONSTRAINT pk_memory_subjects PRIMARY KEY (memory_id, subject_fingerprint),
    CONSTRAINT fk_memory_subjects_tenant_id_repository_id_memory_id_memories
        FOREIGN KEY (tenant_id, repository_id, memory_id)
        REFERENCES memories(tenant_id, repository_id, id) ON DELETE RESTRICT
);
CREATE INDEX ix_memory_subjects_lookup
    ON memory_subjects(tenant_id, repository_id, subject_fingerprint);

CREATE TABLE memory_sources (
    tenant_id UUID NOT NULL,
    repository_id UUID NOT NULL,
    memory_id UUID NOT NULL,
    artifact_id UUID NOT NULL,
    source_role VARCHAR(32) NOT NULL,
    CONSTRAINT pk_memory_sources PRIMARY KEY (memory_id, artifact_id),
    CONSTRAINT fk_memory_sources_tenant_id_repository_id_memory_id_memories
        FOREIGN KEY (tenant_id, repository_id, memory_id)
        REFERENCES memories(tenant_id, repository_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_memory_sources_tenant_id_artifact_id_artifacts
        FOREIGN KEY (tenant_id, artifact_id)
        REFERENCES artifacts(tenant_id, id) ON DELETE RESTRICT,
    CONSTRAINT ck_memory_sources_source_role_values CHECK (
        source_role IN ('source','verification')
    )
);

CREATE TABLE memory_conflict_sets (
    id UUID CONSTRAINT pk_memory_conflict_sets PRIMARY KEY,
    tenant_id UUID NOT NULL,
    repository_id UUID NOT NULL,
    subject_fingerprint VARCHAR(1024) NOT NULL,
    status VARCHAR(16) NOT NULL,
    resolution_memory_id UUID,
    resolution_actor VARCHAR(256),
    resolution_reason TEXT,
    resolution_source_artifact_id UUID,
    created_at TIMESTAMPTZ NOT NULL,
    resolved_at TIMESTAMPTZ,
    CONSTRAINT fk_memory_conflict_sets_tenant_id_repository_id_repositories
        FOREIGN KEY (tenant_id, repository_id)
        REFERENCES repositories(tenant_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_memory_conflict_sets_tenant_id_repository_id_resolution_memory_id_memories
        FOREIGN KEY (tenant_id, repository_id, resolution_memory_id)
        REFERENCES memories(tenant_id, repository_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_memory_conflict_sets_tenant_id_resolution_source_artifact_id_artifacts
        FOREIGN KEY (tenant_id, resolution_source_artifact_id)
        REFERENCES artifacts(tenant_id, id) ON DELETE RESTRICT,
    CONSTRAINT uq_memory_conflict_sets_tenant_id_id UNIQUE (tenant_id, id),
    CONSTRAINT uq_memory_conflict_sets_tenant_repository_id
        UNIQUE (tenant_id, repository_id, id),
    CONSTRAINT ck_memory_conflict_sets_status_values CHECK (status IN ('open','resolved')),
    CONSTRAINT ck_memory_conflict_sets_resolution_complete CHECK (
        (status = 'open' AND resolution_memory_id IS NULL AND resolved_at IS NULL
         AND resolution_actor IS NULL AND resolution_reason IS NULL
         AND resolution_source_artifact_id IS NULL)
        OR
        (status = 'resolved' AND resolution_memory_id IS NOT NULL AND resolved_at IS NOT NULL
         AND resolution_actor IS NOT NULL AND resolution_reason IS NOT NULL
         AND resolution_source_artifact_id IS NOT NULL)
    )
);

CREATE TABLE memory_conflict_members (
    tenant_id UUID NOT NULL,
    repository_id UUID NOT NULL,
    conflict_set_id UUID NOT NULL,
    memory_id UUID NOT NULL,
    CONSTRAINT pk_memory_conflict_members PRIMARY KEY (conflict_set_id, memory_id),
    CONSTRAINT fk_memory_conflict_members_tenant_id_repository_id_conflict_set_id_memory_conflict_sets
        FOREIGN KEY (tenant_id, repository_id, conflict_set_id)
        REFERENCES memory_conflict_sets(tenant_id, repository_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_memory_conflict_members_tenant_id_repository_id_memory_id_memories
        FOREIGN KEY (tenant_id, repository_id, memory_id)
        REFERENCES memories(tenant_id, repository_id, id) ON DELETE RESTRICT
);

CREATE TABLE memory_supersedes (
    id UUID CONSTRAINT pk_memory_supersedes PRIMARY KEY,
    tenant_id UUID NOT NULL,
    repository_id UUID NOT NULL,
    superseding_memory_id UUID NOT NULL,
    superseded_memory_id UUID NOT NULL,
    actor_identity VARCHAR(256) NOT NULL,
    reason TEXT NOT NULL,
    source_artifact_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT fk_memory_supersedes_tenant_id_repository_id_superseding_memory_id_memories
        FOREIGN KEY (tenant_id, repository_id, superseding_memory_id)
        REFERENCES memories(tenant_id, repository_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_memory_supersedes_tenant_id_repository_id_superseded_memory_id_memories
        FOREIGN KEY (tenant_id, repository_id, superseded_memory_id)
        REFERENCES memories(tenant_id, repository_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_memory_supersedes_tenant_id_source_artifact_id_artifacts
        FOREIGN KEY (tenant_id, source_artifact_id)
        REFERENCES artifacts(tenant_id, id) ON DELETE RESTRICT,
    CONSTRAINT uq_memory_supersedes_edge UNIQUE (
        tenant_id, repository_id, superseding_memory_id, superseded_memory_id
    ),
    CONSTRAINT ck_memory_supersedes_not_self CHECK (
        superseding_memory_id <> superseded_memory_id
    )
);

CREATE TABLE code_index_versions (
    id UUID CONSTRAINT pk_code_index_versions PRIMARY KEY,
    tenant_id UUID NOT NULL,
    repository_id UUID NOT NULL,
    commit_sha VARCHAR(64) NOT NULL,
    parser_version VARCHAR(64) NOT NULL,
    indexer_version VARCHAR(64) NOT NULL,
    content_hash VARCHAR(71) NOT NULL,
    artifact_id UUID NOT NULL,
    status VARCHAR(16) NOT NULL,
    quality_score NUMERIC(5,4) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    activated_at TIMESTAMPTZ,
    CONSTRAINT fk_code_index_versions_tenant_id_repository_id_repositories
        FOREIGN KEY (tenant_id, repository_id)
        REFERENCES repositories(tenant_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_code_index_versions_tenant_id_artifact_id_artifacts
        FOREIGN KEY (tenant_id, artifact_id)
        REFERENCES artifacts(tenant_id, id) ON DELETE RESTRICT,
    CONSTRAINT uq_code_index_versions_tenant_id_id UNIQUE (tenant_id, id),
    CONSTRAINT uq_code_index_versions_repository_id UNIQUE (tenant_id, repository_id, id),
    CONSTRAINT ck_code_index_versions_status_values CHECK (
        status IN ('building','ready','active','failed','retired')
    ),
    CONSTRAINT ck_code_index_versions_quality_score_range CHECK (
        quality_score >= 0 AND quality_score <= 1
    ),
    CONSTRAINT ck_code_index_versions_commit_sha_format CHECK (
        commit_sha ~ '^[0-9a-f]{40}([0-9a-f]{24})?$'
    ),
    CONSTRAINT ck_code_index_versions_content_hash_format CHECK (
        content_hash ~ '^sha256:[0-9a-f]{64}$'
    )
);
CREATE INDEX ix_code_index_versions_active
    ON code_index_versions(tenant_id, repository_id, status);

CREATE TABLE code_index_shards (
    id UUID CONSTRAINT pk_code_index_shards PRIMARY KEY,
    tenant_id UUID NOT NULL,
    repository_id UUID NOT NULL,
    index_version_id UUID NOT NULL,
    path VARCHAR(4096) NOT NULL,
    content_hash VARCHAR(71) NOT NULL,
    parser_version VARCHAR(64) NOT NULL,
    artifact_id UUID NOT NULL,
    symbol_count INTEGER NOT NULL,
    CONSTRAINT fk_code_index_shards_tenant_id_repository_id_index_version_id_code_index_versions
        FOREIGN KEY (tenant_id, repository_id, index_version_id)
        REFERENCES code_index_versions(tenant_id, repository_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_code_index_shards_tenant_id_artifact_id_artifacts
        FOREIGN KEY (tenant_id, artifact_id)
        REFERENCES artifacts(tenant_id, id) ON DELETE RESTRICT,
    CONSTRAINT uq_code_index_shards_path UNIQUE (
        tenant_id, repository_id, index_version_id, path
    ),
    CONSTRAINT ck_code_index_shards_symbol_count_nonnegative CHECK (symbol_count >= 0),
    CONSTRAINT ck_code_index_shards_content_hash_format CHECK (
        content_hash ~ '^sha256:[0-9a-f]{64}$'
    )
);

CREATE TABLE code_index_edges (
    id UUID CONSTRAINT pk_code_index_edges PRIMARY KEY,
    tenant_id UUID NOT NULL,
    repository_id UUID NOT NULL,
    index_version_id UUID NOT NULL,
    source_symbol VARCHAR(1024) NOT NULL,
    target_symbol VARCHAR(1024),
    unresolved_expression VARCHAR(1024),
    resolution_method VARCHAR(32) NOT NULL,
    confidence NUMERIC(5,4) NOT NULL,
    source_path VARCHAR(4096) NOT NULL,
    source_line INTEGER NOT NULL,
    indexer_version VARCHAR(64) NOT NULL,
    CONSTRAINT fk_code_index_edges_tenant_id_repository_id_index_version_id_code_index_versions
        FOREIGN KEY (tenant_id, repository_id, index_version_id)
        REFERENCES code_index_versions(tenant_id, repository_id, id) ON DELETE RESTRICT,
    CONSTRAINT ck_code_index_edges_confidence_range CHECK (
        confidence >= 0 AND confidence <= 1
    ),
    CONSTRAINT ck_code_index_edges_source_line_positive CHECK (source_line >= 1),
    CONSTRAINT ck_code_index_edges_one_target CHECK (
        (target_symbol IS NOT NULL) <> (unresolved_expression IS NOT NULL)
    ),
    CONSTRAINT ck_code_index_edges_resolution_method_values CHECK (
        resolution_method IN ('python_ast','tree_sitter','lexical','unresolved')
    )
);

CREATE TABLE task_memory_usages (
    tenant_id UUID NOT NULL,
    task_id UUID NOT NULL,
    memory_id UUID NOT NULL,
    selection_artifact_id UUID NOT NULL,
    used_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT pk_task_memory_usages PRIMARY KEY (task_id, memory_id),
    CONSTRAINT fk_task_memory_usages_tenant_id_task_id_review_tasks
        FOREIGN KEY (tenant_id, task_id)
        REFERENCES review_tasks(tenant_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_task_memory_usages_tenant_id_memory_id_memories
        FOREIGN KEY (tenant_id, memory_id)
        REFERENCES memories(tenant_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_task_memory_usages_tenant_id_selection_artifact_id_artifacts
        FOREIGN KEY (tenant_id, selection_artifact_id)
        REFERENCES artifacts(tenant_id, id) ON DELETE RESTRICT
);

CREATE TABLE task_index_usages (
    tenant_id UUID NOT NULL,
    task_id UUID NOT NULL,
    repository_id UUID NOT NULL,
    index_version_id UUID NOT NULL,
    index_artifact_id UUID NOT NULL,
    used_at TIMESTAMPTZ NOT NULL,
    CONSTRAINT pk_task_index_usages PRIMARY KEY (task_id, index_version_id),
    CONSTRAINT fk_task_index_usages_tenant_id_task_id_review_tasks
        FOREIGN KEY (tenant_id, task_id)
        REFERENCES review_tasks(tenant_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_task_index_usages_tenant_id_repository_id_index_version_id_code_index_versions
        FOREIGN KEY (tenant_id, repository_id, index_version_id)
        REFERENCES code_index_versions(tenant_id, repository_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_task_index_usages_tenant_id_index_artifact_id_artifacts
        FOREIGN KEY (tenant_id, index_artifact_id)
        REFERENCES artifacts(tenant_id, id) ON DELETE RESTRICT
);

GRANT SELECT, INSERT, UPDATE, DELETE ON
    memories, memory_subjects, memory_sources, memory_conflict_sets,
    memory_conflict_members, memory_supersedes, code_index_versions,
    code_index_shards, code_index_edges, task_memory_usages, task_index_usages
TO codereview_app;

DO $$
DECLARE table_name text;
BEGIN
    FOREACH table_name IN ARRAY ARRAY[
        'memories','memory_subjects','memory_sources','memory_conflict_sets',
        'memory_conflict_members','memory_supersedes','code_index_versions',
        'code_index_shards','code_index_edges','task_memory_usages','task_index_usages'
    ]
    LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', table_name);
        EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', table_name);
        EXECUTE format(
            'CREATE POLICY tenant_isolation ON %I USING '
            '(tenant_id = NULLIF(current_setting(''app.tenant_id'', true), '''')::uuid) '
            'WITH CHECK '
            '(tenant_id = NULLIF(current_setting(''app.tenant_id'', true), '''')::uuid)',
            table_name
        );
    END LOOP;
END
$$;
"""

DOWNGRADE_SQL = r"""
DROP TABLE IF EXISTS task_index_usages;
DROP TABLE IF EXISTS task_memory_usages;
DROP TABLE IF EXISTS code_index_edges;
DROP TABLE IF EXISTS code_index_shards;
DROP TABLE IF EXISTS code_index_versions;
DROP TABLE IF EXISTS memory_supersedes;
DROP TABLE IF EXISTS memory_conflict_members;
DROP TABLE IF EXISTS memory_conflict_sets;
DROP TABLE IF EXISTS memory_sources;
DROP TABLE IF EXISTS memory_subjects;
DROP TABLE IF EXISTS memories;
"""


def upgrade() -> None:
    op.execute(UPGRADE_SQL)


def downgrade() -> None:
    op.execute(DOWNGRADE_SQL)
