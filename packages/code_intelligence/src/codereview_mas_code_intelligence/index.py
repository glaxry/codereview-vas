"""Content-addressed incremental Python symbol index with atomic generation switching."""

import ast
import hashlib
import json
from dataclasses import dataclass, replace
from pathlib import PurePosixPath
from uuid import UUID

from codereview_mas_contracts.enums import CallEdgeResolution, IndexGenerationStatus
from codereview_mas_contracts.ids import IndexVersionId, RepositoryId, TenantId


def _digest(content: bytes) -> str:
    return "sha256:" + hashlib.sha256(content).hexdigest()


def _stable_uuid4(value: str) -> UUID:
    raw = bytearray(hashlib.sha256(value.encode("utf-8")).digest()[:16])
    return UUID(bytes=bytes(raw), version=4)


@dataclass(frozen=True)
class IndexedSymbol:
    qualified_name: str
    short_name: str
    kind: str
    path: str
    start_line: int
    end_line: int
    content_hash: str


@dataclass(frozen=True)
class IndexedCallEdge:
    source_symbol: str
    target_symbol: str | None
    unresolved_expression: str | None
    resolution_method: CallEdgeResolution
    confidence: float
    source_path: str
    source_line: int
    indexer_version: str


@dataclass(frozen=True)
class IndexShard:
    path: str
    content_hash: str
    parser_version: str
    shard_hash: str
    symbols: tuple[IndexedSymbol, ...]
    calls: tuple[tuple[str, str, int], ...]


@dataclass(frozen=True)
class IndexGeneration:
    index_version_id: IndexVersionId
    tenant_id: TenantId
    repository_id: RepositoryId
    commit_sha: str
    parser_version: str
    indexer_version: str
    artifact_hash: str
    status: IndexGenerationStatus
    quality_score: float
    shards: tuple[IndexShard, ...]
    edges: tuple[IndexedCallEdge, ...]
    rebuilt_paths: tuple[str, ...]
    reused_paths: tuple[str, ...]


class IndexBuildError(ValueError):
    pass


class IncrementalPythonIndexer:
    def __init__(self, *, indexer_version: str = "1.0.0") -> None:
        self.indexer_version = indexer_version
        self._parse_cache: dict[
            tuple[str, str], tuple[tuple[IndexedSymbol, ...], tuple[tuple[str, str, int], ...]]
        ] = {}
        self._generations: dict[UUID, IndexGeneration] = {}
        self._active: dict[tuple[UUID, UUID], UUID] = {}

    @property
    def generations(self) -> tuple[IndexGeneration, ...]:
        return tuple(self._generations.values())

    def active(self, tenant_id: TenantId, repository_id: RepositoryId) -> IndexGeneration | None:
        version_id = self._active.get((tenant_id.root, repository_id.root))
        return self._generations.get(version_id) if version_id is not None else None

    def build_candidate(
        self,
        *,
        tenant_id: TenantId,
        repository_id: RepositoryId,
        commit_sha: str,
        parser_version: str,
        files: dict[str, bytes],
    ) -> IndexGeneration:
        if not _valid_sha(commit_sha):
            raise IndexBuildError("commit_sha must be a 40 or 64 character lowercase Git SHA")
        previous = self.active(tenant_id, repository_id)
        previous_by_path = {shard.path: shard for shard in previous.shards} if previous else {}
        shards: list[IndexShard] = []
        rebuilt: list[str] = []
        reused: list[str] = []
        for path in sorted(files):
            _validate_path(path)
            if not path.endswith(".py"):
                continue
            content = files[path]
            content_hash = _digest(content)
            old = previous_by_path.get(path)
            if (
                old is not None
                and old.content_hash == content_hash
                and old.parser_version == parser_version
            ):
                shards.append(old)
                reused.append(path)
                continue
            cache_key = (content_hash, parser_version)
            parsed = self._parse_cache.get(cache_key)
            if parsed is None:
                parsed = _parse_python(path, content)
                self._parse_cache[cache_key] = parsed
            symbols, calls = parsed
            shard_key = "\0".join(
                (str(repository_id), commit_sha, path, content_hash, parser_version)
            ).encode("utf-8")
            shards.append(
                IndexShard(
                    path=path,
                    content_hash=content_hash,
                    parser_version=parser_version,
                    shard_hash=_digest(shard_key),
                    symbols=symbols,
                    calls=calls,
                )
            )
            rebuilt.append(path)
        edges = _resolve_edges(tuple(shards), self.indexer_version)
        payload = {
            "tenant_id": str(tenant_id),
            "repository_id": str(repository_id),
            "commit_sha": commit_sha,
            "parser_version": parser_version,
            "indexer_version": self.indexer_version,
            "shards": [(shard.path, shard.shard_hash) for shard in shards],
            "edges": [
                (
                    edge.source_symbol,
                    edge.target_symbol,
                    edge.unresolved_expression,
                    edge.resolution_method,
                    edge.source_line,
                )
                for edge in edges
            ],
        }
        artifact_hash = _digest(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        )
        version_id = IndexVersionId(
            _stable_uuid4(f"{repository_id}:{commit_sha}:{parser_version}:{artifact_hash}")
        )
        candidate = IndexGeneration(
            index_version_id=version_id,
            tenant_id=tenant_id,
            repository_id=repository_id,
            commit_sha=commit_sha,
            parser_version=parser_version,
            indexer_version=self.indexer_version,
            artifact_hash=artifact_hash,
            status=IndexGenerationStatus.READY,
            quality_score=0.0,
            shards=tuple(shards),
            edges=edges,
            rebuilt_paths=tuple(rebuilt),
            reused_paths=tuple(reused),
        )
        self._generations[version_id.root] = candidate
        return candidate

    def validate_and_activate(
        self,
        candidate_id: IndexVersionId,
        *,
        expected_symbols: frozenset[str],
        minimum_recall: float,
    ) -> IndexGeneration:
        candidate = self._require_generation(candidate_id)
        actual = {symbol.qualified_name for shard in candidate.shards for symbol in shard.symbols}
        recall = (
            len(actual.intersection(expected_symbols)) / len(expected_symbols)
            if expected_symbols
            else 1.0
        )
        if recall < minimum_recall:
            failed = replace(candidate, status=IndexGenerationStatus.FAILED, quality_score=recall)
            self._generations[candidate_id.root] = failed
            return failed
        key = (candidate.tenant_id.root, candidate.repository_id.root)
        previous_id = self._active.get(key)
        if previous_id is not None and previous_id != candidate_id.root:
            self._generations[previous_id] = replace(
                self._generations[previous_id], status=IndexGenerationStatus.RETIRED
            )
        active = replace(candidate, status=IndexGenerationStatus.ACTIVE, quality_score=recall)
        self._generations[candidate_id.root] = active
        self._active[key] = candidate_id.root
        return active

    def rollback(self, index_version_id: IndexVersionId) -> IndexGeneration:
        generation = self._require_generation(index_version_id)
        if generation.status is IndexGenerationStatus.FAILED:
            raise IndexBuildError("failed index generation cannot be activated")
        key = (generation.tenant_id.root, generation.repository_id.root)
        current_id = self._active.get(key)
        if current_id is not None and current_id != index_version_id.root:
            self._generations[current_id] = replace(
                self._generations[current_id], status=IndexGenerationStatus.RETIRED
            )
        active = replace(generation, status=IndexGenerationStatus.ACTIVE)
        self._generations[index_version_id.root] = active
        self._active[key] = index_version_id.root
        return active

    def search_symbols(
        self, tenant_id: TenantId, repository_id: RepositoryId, query: str, *, top_k: int
    ) -> tuple[IndexedSymbol, ...]:
        generation = self.active(tenant_id, repository_id)
        if generation is None:
            return ()
        terms = {term.lower() for term in query.replace(".", " ").replace("::", " ").split()}
        symbols = [symbol for shard in generation.shards for symbol in shard.symbols]
        return tuple(
            sorted(
                symbols,
                key=lambda symbol: (
                    -sum(term in symbol.qualified_name.lower() for term in terms),
                    symbol.qualified_name,
                ),
            )[:top_k]
        )

    def _require_generation(self, index_version_id: IndexVersionId) -> IndexGeneration:
        generation = self._generations.get(index_version_id.root)
        if generation is None:
            raise IndexBuildError("unknown index generation")
        return generation


class _IndexVisitor(ast.NodeVisitor):
    def __init__(self, path: str, content: bytes) -> None:
        self.path = path
        self.content = content
        self.scope: list[str] = []
        self.symbols: list[IndexedSymbol] = []
        self.calls: list[tuple[str, str, int]] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._visit_definition(node, "class")

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._visit_definition(node, "method" if self.scope else "function")

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._visit_definition(node, "method" if self.scope else "function")

    def _visit_definition(
        self, node: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef, kind: str
    ) -> None:
        qualified = ".".join(
            [self.path.removesuffix(".py").replace("/", "."), *self.scope, node.name]
        )
        segment = ast.get_source_segment(self.content.decode("utf-8"), node) or node.name
        self.symbols.append(
            IndexedSymbol(
                qualified_name=qualified,
                short_name=node.name,
                kind=kind,
                path=self.path,
                start_line=node.lineno,
                end_line=node.end_lineno or node.lineno,
                content_hash=_digest(segment.encode("utf-8")),
            )
        )
        for child in ast.walk(node):
            if isinstance(child, ast.Call):
                expression = _call_name(child.func)
                if expression is not None:
                    self.calls.append((qualified, expression, child.lineno))
        self.scope.append(node.name)
        for child in node.body:
            self.visit(child)
        self.scope.pop()


def _parse_python(
    path: str, content: bytes
) -> tuple[tuple[IndexedSymbol, ...], tuple[tuple[str, str, int], ...]]:
    try:
        module = ast.parse(content.decode("utf-8"), filename=path)
    except (SyntaxError, UnicodeDecodeError) as exc:
        raise IndexBuildError(f"cannot parse {path}: {exc}") from exc
    visitor = _IndexVisitor(path, content)
    visitor.visit(module)
    return tuple(visitor.symbols), tuple(dict.fromkeys(visitor.calls))


def _resolve_edges(
    shards: tuple[IndexShard, ...], indexer_version: str
) -> tuple[IndexedCallEdge, ...]:
    by_short: dict[str, list[IndexedSymbol]] = {}
    for shard in shards:
        for symbol in shard.symbols:
            by_short.setdefault(symbol.short_name, []).append(symbol)
    edges: list[IndexedCallEdge] = []
    for shard in shards:
        for source, expression, line in shard.calls:
            short_name = expression.rsplit(".", 1)[-1]
            targets = by_short.get(short_name, [])
            resolved = targets[0] if len(targets) == 1 else None
            edges.append(
                IndexedCallEdge(
                    source_symbol=source,
                    target_symbol=resolved.qualified_name if resolved else None,
                    unresolved_expression=None if resolved else expression,
                    resolution_method=(
                        CallEdgeResolution.PYTHON_AST if resolved else CallEdgeResolution.UNRESOLVED
                    ),
                    confidence=0.75 if resolved else 0.0,
                    source_path=shard.path,
                    source_line=line,
                    indexer_version=indexer_version,
                )
            )
    return tuple(edges)


def _call_name(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _call_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    return None


def _validate_path(path: str) -> None:
    parsed = PurePosixPath(path)
    if parsed.is_absolute() or ".." in parsed.parts or "\\" in path:
        raise IndexBuildError("index path must be repository-relative POSIX")


def _valid_sha(value: str) -> bool:
    return len(value) in {40, 64} and all(character in "0123456789abcdef" for character in value)
