# Content-addressed incremental Python index

## Identity and reuse

An immutable shard identity includes repository, commit, normalized path,
content hash and parser version. Parsed syntax payloads use a separate
`content_hash + parser_version` cache so unchanged content can be reused across
commits without changing the immutable generation identity.

Only safe repository-relative `.py` paths enter the Python index. Invalid
UTF-8, invalid syntax and traversal paths fail the candidate build. A parser
version change invalidates every shard even when file content is unchanged.

## Edges and confidence

Each call edge records source symbol and location, target symbol or unresolved
expression, resolution method, confidence and indexer version. The Phase 4
Python AST adapter assigns `python_ast/0.75` only when a short name resolves to
one unique definition. Ambiguous and missing targets remain
`unresolved/0.0`. No model-generated call edge is accepted.

## Dual-index switch

1. Build a `ready` candidate without changing the active generation.
2. Compare expected-symbol recall and the configured minimum.
3. Mark a failing candidate `failed` and keep the old index active.
4. Atomically mark a passing candidate `active` and the previous version
   `retired`.
5. Roll back only to a non-failed immutable generation.

The evaluation baseline records changed-file rebuild ratio against the old
full-rebuild path, symbol recall@K, index time and serialized size. Optimizing
one metric cannot bypass the quality threshold.
