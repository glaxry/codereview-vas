"""Bounded Python AST/Tree-sitter change and impact analysis."""

import ast
import hashlib
import re
from dataclasses import dataclass
from uuid import UUID

import tree_sitter_python
from codereview_mas_contracts.common import CodeLocation, ToolInvocationRef
from codereview_mas_contracts.enums import ContextRelation, ResolutionMethod, TrustLabel
from codereview_mas_contracts.ids import RepositoryId, TaskId, TenantId, ToolInvocationId
from codereview_mas_contracts.phase1 import (
    ChangedFile,
    ChangedHunk,
    ChangeSet,
    ImpactEdge,
    ParsedSymbol,
)
from tree_sitter import Language, Parser

from .git import SafeGitRepository

_HUNK_HEADER = re.compile(
    r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@",
    flags=re.MULTILINE,
)


@dataclass(frozen=True)
class AnalysisLimits:
    max_files: int = 256
    max_file_bytes: int = 1_000_000
    max_symbols: int = 2048
    max_graph_edges: int = 4096
    max_graph_depth: int = 2
    max_context_bytes: int = 250_000


@dataclass(frozen=True)
class ContextSource:
    path: str
    line_start: int
    line_end: int
    symbol: str | None
    relation: ContextRelation
    score: float
    trust: TrustLabel
    content: bytes


@dataclass(frozen=True)
class AnalysisResult:
    change_set: ChangeSet
    sources: tuple[ContextSource, ...]


@dataclass(frozen=True)
class _SymbolRecord:
    symbol: ParsedSymbol
    short_name: str
    calls: tuple[str, ...]


class _PythonVisitor(ast.NodeVisitor):
    def __init__(self, *, path: str, source_lines: list[str]) -> None:
        self.path = path
        self.source_lines = source_lines
        self.scope: list[str] = []
        self.records: list[_SymbolRecord] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._visit_symbol(node, "class")

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_symbol(node, "method" if self.scope else "function")

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_symbol(node, "method" if self.scope else "function")

    def _visit_symbol(
        self,
        node: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef,
        kind: str,
    ) -> None:
        qualified = ".".join(
            [self.path.removesuffix(".py").replace("/", "."), *self.scope, node.name]
        )
        end_line = node.end_lineno or node.lineno
        snippet = "\n".join(self.source_lines[node.lineno - 1 : end_line]).encode("utf-8")
        calls = tuple(sorted(set(_collect_calls(node))))
        self.records.append(
            _SymbolRecord(
                symbol=ParsedSymbol(
                    qualified_name=qualified,
                    kind=kind,
                    location=CodeLocation(
                        path=self.path,
                        start_line=node.lineno,
                        end_line=end_line,
                        content_hash=_digest(snippet),
                    ),
                    parser=ResolutionMethod.PYTHON_AST,
                    parser_version="1.0.0",
                ),
                short_name=node.name,
                calls=calls,
            )
        )
        self.scope.append(node.name)
        for child in node.body:
            self.visit(child)
        self.scope.pop()


def _collect_calls(node: ast.AST) -> list[str]:
    calls: list[str] = []
    for child in ast.walk(node):
        if isinstance(child, ast.Call):
            if isinstance(child.func, ast.Name):
                calls.append(child.func.id)
            elif isinstance(child.func, ast.Attribute):
                calls.append(child.func.attr)
    return calls


def _digest(content: bytes) -> str:
    return "sha256:" + hashlib.sha256(content).hexdigest()


def _stable_tool_id(value: str) -> ToolInvocationId:
    raw = bytearray(hashlib.sha256(value.encode("utf-8")).digest()[:16])
    return ToolInvocationId(UUID(bytes=bytes(raw), version=4))


def _parse_hunks(path: str, patch: str) -> tuple[ChangedHunk, ...]:
    matches = list(_HUNK_HEADER.finditer(patch))
    hunks: list[ChangedHunk] = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(patch)
        hunks.append(
            ChangedHunk(
                path=path,
                old_start=int(match.group(1)),
                old_lines=int(match.group(2) or "1"),
                new_start=int(match.group(3)),
                new_lines=int(match.group(4) or "1"),
                patch=patch[match.start() : end].rstrip(),
            )
        )
    return tuple(hunks)


def _intersects_hunks(symbol: ParsedSymbol, hunks: tuple[ChangedHunk, ...]) -> bool:
    return any(
        hunk.new_lines > 0
        and symbol.location.start_line <= hunk.new_start + hunk.new_lines - 1
        and symbol.location.end_line >= hunk.new_start
        for hunk in hunks
    )


def analyze_python_changes(
    repository: SafeGitRepository,
    *,
    tenant_id: TenantId,
    task_id: TaskId,
    repository_id: RepositoryId,
    base_ref: str,
    head_ref: str,
    limits: AnalysisLimits,
) -> AnalysisResult:
    base_sha = repository.resolve_commit(base_ref)
    head_sha = repository.resolve_commit(head_ref)
    changed_paths = repository.changed_paths(base_sha, head_sha)
    if len(changed_paths) > limits.max_files:
        raise ValueError("changed file count exceeds configured budget")

    parser = Parser(Language(tree_sitter_python.language()))
    files: list[ChangedFile] = []
    all_records: list[_SymbolRecord] = []
    changed_names: set[str] = set()
    sources: list[ContextSource] = []
    used_context_bytes = 0

    for path, previous_path, status in changed_paths:
        patch = repository.diff_for_path(base_sha, head_sha, path)
        hunks = _parse_hunks(path, patch)
        content: bytes | None = None
        records: list[_SymbolRecord] = []
        if status != "deleted":
            content = repository.read_file(head_sha, path, max_bytes=limits.max_file_bytes)
        if content is not None and path.endswith(".py"):
            tree = parser.parse(content)
            if tree.root_node.has_error:
                raise ValueError(f"Tree-sitter rejected invalid Python syntax in {path}")
            text = content.decode("utf-8", errors="strict")
            module = ast.parse(text, filename=path)
            visitor = _PythonVisitor(path=path, source_lines=text.splitlines())
            visitor.visit(module)
            records = visitor.records
            all_records.extend(records)
            for record in records:
                if _intersects_hunks(record.symbol, hunks):
                    changed_names.add(record.short_name)
                    location = record.symbol.location
                    snippet = "\n".join(
                        text.splitlines()[location.start_line - 1 : location.end_line]
                    ).encode("utf-8")
                    if (
                        len(sources) < limits.max_symbols
                        and used_context_bytes + len(snippet) <= limits.max_context_bytes
                    ):
                        sources.append(
                            ContextSource(
                                path=path,
                                line_start=location.start_line,
                                line_end=location.end_line,
                                symbol=record.symbol.qualified_name,
                                relation=ContextRelation.CHANGED_SYMBOL,
                                score=1.0,
                                trust=TrustLabel.UNTRUSTED_REPOSITORY_CONTENT,
                                content=snippet,
                            )
                        )
                        used_context_bytes += len(snippet)
        files.append(
            ChangedFile(
                path=path,
                previous_path=previous_path,
                status=status,
                content_hash=_digest(content) if content is not None else None,
                hunks=hunks,
            )
        )

    if len(all_records) > limits.max_symbols:
        all_records = all_records[: limits.max_symbols]
    edges: list[ImpactEdge] = []
    if limits.max_graph_depth > 0:
        for record in all_records:
            for call in record.calls:
                if call in changed_names or record.short_name in changed_names:
                    edges.append(
                        ImpactEdge(
                            source_symbol=record.symbol.qualified_name,
                            target_symbol=call,
                            relation=(
                                ContextRelation.CALLEE
                                if record.short_name in changed_names
                                else ContextRelation.CALLER
                            ),
                            confidence=0.65,
                            resolution_method=ResolutionMethod.PYTHON_AST,
                        )
                    )
                    if len(edges) >= limits.max_graph_edges:
                        break
            if len(edges) >= limits.max_graph_edges:
                break

    changed_symbols = tuple(
        record.symbol for record in all_records if record.short_name in changed_names
    )
    invocation_seed = f"{repository_id}:{base_sha}:{head_sha}:python-change-intelligence-v1"
    tool_invocation = ToolInvocationRef(
        invocation_id=_stable_tool_id(invocation_seed),
        tool_name="python-change-intelligence",
        tool_version="1.0.0",
    )
    return AnalysisResult(
        change_set=ChangeSet(
            tenant_id=tenant_id,
            task_id=task_id,
            repository_id=repository_id,
            base_sha=base_sha,
            head_sha=head_sha,
            files=tuple(files),
            changed_symbols=changed_symbols,
            impact_edges=tuple(edges),
            tool_invocations=(tool_invocation,),
        ),
        sources=tuple(sources),
    )
