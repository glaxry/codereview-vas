# D05 Phase 1 no-execution boundary

The scoped Phase 1 slice never executes repository code. Git operations are
read-only object/diff commands with hooks disabled, terminal prompting disabled,
bounded timeouts and explicit `--` path separation. Python files are parsed as
untrusted bytes and are never imported.

Consequently this slice does not claim the full D05 rootless Docker execution
baseline. That work remains mandatory before any build, test, Patch validation
or repository-declared command is enabled. ADR-0002 records this deliberate
scope boundary. Security tests reject host-root escape, path traversal,
ambiguous Git revision syntax and execution-plane imports in the API.
