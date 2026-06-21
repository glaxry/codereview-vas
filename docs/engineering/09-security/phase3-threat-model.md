# Phase 3 threat model

## Assets and boundaries

Protected assets are host files and sockets, control-plane PostgreSQL, model/CI/signing credentials,
other tenants' repositories and Artifacts, and the integrity of verification evidence. Repository
source, archives, dependency metadata, comments, prompts, patches, test output, and generated tests
are untrusted.

The control plane prepares immutable commands and ArtifactRefs but never executes repository code.
The dependency stage may download hash-locked packages through an allowlist proxy and cannot run
project scripts. The test stage receives a task worktree and no network or platform credential. Tool
facts are persisted before an event references them.

## Abuse cases and controls

| Abuse case | Prevent/detect control | Required outcome |
| --- | --- | --- |
| Prompt injection | Trust labels; repository text never becomes agent instruction | Untrusted content |
| ZIP/TAR traversal or symlink escape | Resolve-before-write; reject links/non-regular members | SecurityFinding |
| Fork/process bomb | PID 128, CPU 1, wall-time kill | PolicyDenied |
| Disk/memory exhaustion | bounded tmpfs and 512 MiB cgroup | PolicyDenied |
| Network exfiltration | `network=none` during build/test | PolicyDenied |
| Secret/host socket access | explicit environment allowlist; no host mounts/socket | PolicyDenied |
| Malicious dependency script | source read-only; no repository execution in prepare | PolicyDenied |
| Vulnerable dependency/image | OSV + Trivy + SPDX + digest/Cosign provenance | SecurityFinding |
| Weak tests | touched-line mutation and bounded property/differential checks | FAIL or INCONCLUSIVE |
| Flaky result | initial run plus two controlled reruns | HUMAN_REVIEW, never PASS |

Security blocks are reported as `SECURITY`, not ordinary test failures. Scanner/tool absence or
budget exhaustion is inconclusive. Evidence contains paths, rule IDs and hashes but no matched secret
value or full source text.

## Residual risk

Docker shares a kernel and Docker Desktop lacks the production rootless/AppArmor/gVisor combination.
Local acceptance therefore does not authorize hostile multi-tenant production execution. Production
must rerun the same negative library under rootless `runsc` and managed CI signing before release.
