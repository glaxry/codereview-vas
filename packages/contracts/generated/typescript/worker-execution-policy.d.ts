/* Generated from worker-execution-policy.v1.json; do not edit. */

/**
 * @maxItems 32
 */
export type AllowedNetworkHosts = string[];
/**
 * @maxItems 32
 */
export type AllowedTools = string[];
export type CallTimeoutSeconds = number;
export type ExecuteRepositoryCode = boolean;
export type HeartbeatTimeoutSeconds = number;
export type MaxAttempts = number;
export type ModelAccess = boolean;
/**
 * This interface was referenced by `WorkerExecutionPolicy`'s JSON-Schema
 * via the `definition` "NetworkAccess".
 */
export type NetworkAccess = "deny" | "allowlist";
/**
 * This interface was referenced by `WorkerExecutionPolicy`'s JSON-Schema
 * via the `definition` "RepositoryAccess".
 */
export type RepositoryAccess = "none" | "read_only" | "artifact_only";
/**
 * @minItems 1
 * @maxItems 32
 */
export type RetryRules = [RetryRule, ...RetryRule[]];
/**
 * This interface was referenced by `WorkerExecutionPolicy`'s JSON-Schema
 * via the `definition` "WorkerErrorCode".
 */
export type WorkerErrorCode =
  | "WORKER_INVALID_INPUT"
  | "WORKER_POLICY_DENIED"
  | "WORKER_DEADLINE_EXCEEDED"
  | "WORKER_HEARTBEAT_EXPIRED"
  | "WORKER_CANCELLED"
  | "WORKER_RESOURCE_EXHAUSTED"
  | "WORKER_TOOL_FAILURE"
  | "WORKER_MODEL_FAILURE"
  | "WORKER_OUTPUT_SCHEMA_INVALID"
  | "WORKER_ARTIFACT_NOT_FOUND"
  | "WORKER_LATE_RESULT";
export type InitialBackoffSeconds = number;
export type MaxAttempts1 = number;
export type MaxBackoffSeconds = number;
export type Retryable = boolean;
/**
 * This interface was referenced by `WorkerExecutionPolicy`'s JSON-Schema
 * via the `definition` "WorkerKind".
 */
export type WorkerKind =
  | "change_intelligence"
  | "review"
  | "issue_judge"
  | "patch_synthesis"
  | "verification"
  | "report";
export type WorkspaceWrite = boolean;
export type WriteLongTermMemory = boolean;

export interface WorkerExecutionPolicy {
  allowed_network_hosts?: AllowedNetworkHosts;
  allowed_tools: AllowedTools;
  call_timeout_seconds: CallTimeoutSeconds;
  execute_repository_code: ExecuteRepositoryCode;
  heartbeat_timeout_seconds: HeartbeatTimeoutSeconds;
  max_attempts: MaxAttempts;
  model_access: ModelAccess;
  network_access: NetworkAccess;
  repository_access: RepositoryAccess;
  retry_rules: RetryRules;
  worker: WorkerKind;
  workspace_write: WorkspaceWrite;
  write_long_term_memory: WriteLongTermMemory;
}
/**
 * This interface was referenced by `WorkerExecutionPolicy`'s JSON-Schema
 * via the `definition` "RetryRule".
 */
export interface RetryRule {
  error_code: WorkerErrorCode;
  initial_backoff_seconds: InitialBackoffSeconds;
  max_attempts: MaxAttempts1;
  max_backoff_seconds: MaxBackoffSeconds;
  retryable: Retryable;
}
