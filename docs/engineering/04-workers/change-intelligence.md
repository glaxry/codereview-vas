# Change Intelligence Worker contract

## Purpose / non-goals

Resolve base/head commits, produce diff/hunks, parse changed Python symbols,
expand bounded static call/reference impact and build Context Pack inputs. It
does not import modules, run tests, execute hooks, use a model or write a
worktree.

## Contract and artifacts

- Command: `AnalyzeChangesCommand`.
- Inputs: registered repository ID, full or safely resolved refs and budgets.
- Outputs: `ChangeSet` and `ContextPack` artifacts.
- Tools: Git argument arrays, Python AST, Tree-sitter Python.
- Permissions: repository read-only, no workspace write, network denied, no
  secrets, no repository-code execution.

Call timeout is 120 seconds, heartbeat timeout 30 seconds and maximum attempts
two. Tool failure may retry once; invalid input/path/ref or policy denial does
not retry. Cancellation stops before the next Artifact write. An expired lease
rejects the late result.

Required observability is tenant/repository/task, base/head SHA, parser/tool
versions, bounds, Artifact hashes, duration and retry outcome. Source bodies are
not trace attributes.
