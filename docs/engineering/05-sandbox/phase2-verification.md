# D05 Phase 2 candidate sandbox

- Image: `deploy/sandbox/Dockerfile.phase2`
- Profile: `deploy/sandbox/phase2-profile.json`
- Runtime check: `python -m tools.check_phase2_sandbox`

The Worker creates the baseline and each candidate as a separate detached Git
worktree. Repository commands run as UID/GID 65532 with no network, no Linux
capabilities, no-new-privileges, a read-only container root and bounded
CPU/memory/PID/time. Only the current worktree is mounted writable. No host
environment or credentials are passed to the container. Candidate and baseline
caches are not shared.

The runtime image pins Python 3.14.4, pytest 9.1.1, coverage.py 7.14.1 and Ruff
0.15.18. Local acceptance uses Docker Desktop without WSL and validates the
effective container restrictions. Production acceptance still requires
supply-chain evidence and the gVisor policy described by D05.

Tool failure, timeout and missing coverage are not Patch success. They map to
infrastructure, budget or inconclusive outcomes and cannot satisfy a hard gate.
