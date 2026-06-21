/* Generated from review-prompt-input.v1.json; do not edit. */

export type Content = string;
export type LineEnd = number;
export type LineStart = number;
export type Path = string;
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "TrustLabel".
 */
export type TrustLabel = "trusted_tool_fact" | "untrusted_repository_content" | "untrusted_user_text";
/**
 * @maxItems 4096
 */
export type Contents = PromptContextContent[];
export type BaseSha = string;
export type MaxBytes = number;
export type MaxEstimatedTokens = number;
export type MaxGraphDepth = number;
export type MaxItems = number;
export type MaxSymbols = number;
export type Truncated = boolean;
export type UsedBytes = number;
export type UsedEstimatedTokens = number;
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "ArtifactId".
 */
export type ArtifactId = string;
export type ContentHash = string;
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "ArtifactKind".
 */
export type ArtifactKind = "code_snapshot" | "context_pack" | "tool_output" | "patch" | "verification" | "report";
export type MediaType = string;
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "Sensitivity".
 */
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type SizeBytes = number;
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "ContextPackId".
 */
export type ContextPackId = string;
export type HeadSha = string;
export type LineEnd1 = number;
export type LineStart1 = number;
export type Path1 = string;
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "ContextRelation".
 */
export type ContextRelation = "changed_hunk" | "changed_symbol" | "caller" | "callee" | "reference";
export type RetrievalScore = number;
export type Symbol = string | null;
/**
 * @maxItems 4096
 */
export type Items = ContextItem[];
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "RepositoryId".
 */
export type RepositoryId = string;
export type Task = string;
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
export type StrategyId = string;

export interface ReviewPromptInput {
  contents: Contents;
  context_pack: ContextPack;
  strategy_id: StrategyId;
}
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "PromptContextContent".
 */
export interface PromptContextContent {
  content: Content;
  line_end: LineEnd;
  line_start: LineStart;
  path: Path;
  trust: TrustLabel;
}
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "ContextPack".
 */
export interface ContextPack {
  base_sha: BaseSha;
  budget: ContextBudget;
  change_set_artifact: ArtifactRef;
  context_pack_id: ContextPackId;
  head_sha: HeadSha;
  items: Items;
  repository_id: RepositoryId;
  task: Task;
  task_id: TaskId;
  tenant_id: TenantId;
}
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "ContextBudget".
 */
export interface ContextBudget {
  max_bytes: MaxBytes;
  max_estimated_tokens: MaxEstimatedTokens;
  max_graph_depth: MaxGraphDepth;
  max_items: MaxItems;
  max_symbols: MaxSymbols;
  truncated: Truncated;
  used_bytes: UsedBytes;
  used_estimated_tokens: UsedEstimatedTokens;
}
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "ArtifactRef".
 */
export interface ArtifactRef {
  artifact_id: ArtifactId;
  content_hash: ContentHash;
  kind: ArtifactKind;
  media_type: MediaType;
  sensitivity: Sensitivity;
  size_bytes: SizeBytes;
  tenant_id: TenantId;
}
/**
 * This interface was referenced by `ReviewPromptInput`'s JSON-Schema
 * via the `definition` "ContextItem".
 */
export interface ContextItem {
  artifact: ArtifactRef;
  line_end: LineEnd1;
  line_start: LineStart1;
  path: Path1;
  relation: ContextRelation;
  retrieval_score: RetrievalScore;
  symbol?: Symbol;
  trust: TrustLabel;
}
