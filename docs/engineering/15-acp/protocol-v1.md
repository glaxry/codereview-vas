# ACP/IDE protocol v1

Version 1.0.0. Owner: IDE/API. The client and server negotiate an exact protocol
version and capability intersection. The mapping is explicit: review start
creates a task card; accepted Issue adds a located diagnostic; completed Patch
shows an immutable diff Artifact; verification updates progress; policy shows
the decision/actions; cancellation stops progress while preserving evidence.

Projection is ordered per task, deduplicated by event ID and rebuilt after an
`after` cursor. Approve/reject actions are tenant/session scoped, idempotent and
audited with actor, reason and target Artifact hash. Remote workspaces require
immutable base/head commit SHAs. Dirty local workspaces require a content hash,
are marked dirty and cannot carry a remote `head_sha`, preventing identity
confusion. IDE publication and external service registration are not performed.
