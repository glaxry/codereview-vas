/* Generated from change-set.v1.json; do not edit. */

export type BaseSha = string;
export type Kind = string;
export type ContentHash = string;
export type EndLine = number;
export type Path = string;
export type StartLine = number;
/**
 * This interface was referenced by `ChangeSet`'s JSON-Schema
 * via the `definition` "ResolutionMethod".
 */
export type ResolutionMethod = "python_ast" | "tree_sitter" | "lexical";
export type ParserVersion = string;
export type QualifiedName = string;
/**
 * @maxItems 4096
 */
export type ChangedSymbols = ParsedSymbol[];
export type ContentHash1 = string | null;
export type NewLines = number;
export type NewStart = number;
export type OldLines = number;
export type OldStart = number;
export type Patch = string;
export type Path1 = string;
/**
 * @maxItems 256
 */
export type Hunks = ChangedHunk[];
export type Path2 = string;
export type PreviousPath = string | null;
export type Status = string;
/**
 * @maxItems 2048
 */
export type Files = ChangedFile[];
export type HeadSha = string;
export type Confidence = number;
/**
 * This interface was referenced by `ChangeSet`'s JSON-Schema
 * via the `definition` "ContextRelation".
 */
export type ContextRelation = "changed_hunk" | "changed_symbol" | "caller" | "callee" | "reference";
export type SourceSymbol = string;
export type TargetSymbol = string;
/**
 * @maxItems 8192
 */
export type ImpactEdges = ImpactEdge[];
/**
 * This interface was referenced by `ChangeSet`'s JSON-Schema
 * via the `definition` "RepositoryId".
 */
export type RepositoryId = string;
/**
 * This interface was referenced by `ChangeSet`'s JSON-Schema
 * via the `definition` "TaskId".
 */
export type TaskId = string;
/**
 * This interface was referenced by `ChangeSet`'s JSON-Schema
 * via the `definition` "TenantId".
 */
export type TenantId = string;
/**
 * @minItems 1
 * @maxItems 32
 */
export type ToolInvocations = [ToolInvocationRef, ...ToolInvocationRef[]];
/**
 * This interface was referenced by `ChangeSet`'s JSON-Schema
 * via the `definition` "ToolInvocationId".
 */
export type ToolInvocationId = string;
export type ToolName = string;
export type ToolVersion = string;

export interface ChangeSet {
  base_sha: BaseSha;
  changed_symbols?: ChangedSymbols;
  files: Files;
  head_sha: HeadSha;
  impact_edges?: ImpactEdges;
  repository_id: RepositoryId;
  task_id: TaskId;
  tenant_id: TenantId;
  tool_invocations: ToolInvocations;
}
/**
 * This interface was referenced by `ChangeSet`'s JSON-Schema
 * via the `definition` "ParsedSymbol".
 */
export interface ParsedSymbol {
  kind: Kind;
  location: CodeLocation;
  parser: ResolutionMethod;
  parser_version: ParserVersion;
  qualified_name: QualifiedName;
}
/**
 * This interface was referenced by `ChangeSet`'s JSON-Schema
 * via the `definition` "CodeLocation".
 */
export interface CodeLocation {
  content_hash: ContentHash;
  end_line: EndLine;
  path: Path;
  start_line: StartLine;
}
/**
 * This interface was referenced by `ChangeSet`'s JSON-Schema
 * via the `definition` "ChangedFile".
 */
export interface ChangedFile {
  content_hash?: ContentHash1;
  hunks?: Hunks;
  path: Path2;
  previous_path?: PreviousPath;
  status: Status;
}
/**
 * This interface was referenced by `ChangeSet`'s JSON-Schema
 * via the `definition` "ChangedHunk".
 */
export interface ChangedHunk {
  new_lines: NewLines;
  new_start: NewStart;
  old_lines: OldLines;
  old_start: OldStart;
  patch: Patch;
  path: Path1;
}
/**
 * This interface was referenced by `ChangeSet`'s JSON-Schema
 * via the `definition` "ImpactEdge".
 */
export interface ImpactEdge {
  confidence: Confidence;
  relation: ContextRelation;
  resolution_method: ResolutionMethod;
  source_symbol: SourceSymbol;
  target_symbol: TargetSymbol;
}
/**
 * This interface was referenced by `ChangeSet`'s JSON-Schema
 * via the `definition` "ToolInvocationRef".
 */
export interface ToolInvocationRef {
  invocation_id: ToolInvocationId;
  tool_name: ToolName;
  tool_version: ToolVersion;
}
