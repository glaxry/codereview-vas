from pathlib import Path

import pytest
from codereview_mas_artifacts import LocalArtifactStore
from codereview_mas_contracts import IssueStatus
from codereview_mas_workflow import PatchProposal, PatchSynthesisService
from pydantic import ValidationError

from tools.sample_contracts import ACCEPTED_ISSUE, CONTEXT_PACK, ISSUE, MODEL_INVOCATION

DIFF = """diff --git a/src/auth.py b/src/auth.py
index eeeeeee..fffffff 100644
--- a/src/auth.py
+++ b/src/auth.py
@@ -10,1 +10,2 @@
-    return verify(token)
+    if not token: raise ValueError("empty")
+    return verify(token)
"""


def test_synthesis_requires_accepted_issue_and_two_candidates(tmp_path: Path) -> None:
    service = PatchSynthesisService(LocalArtifactStore(tmp_path / "artifacts"))
    proposals = (
        PatchProposal(diff=DIFF, intent="Reject empty tokens.", hypothesis="Guard first."),
        PatchProposal(
            diff=DIFF.replace("not token", "token == ''"),
            intent="Reject the empty string.",
            hypothesis="Guard the exact invalid value.",
        ),
    )
    candidates = service.synthesize(
        issue=ACCEPTED_ISSUE,
        context_pack=CONTEXT_PACK,
        base_sha="c" * 40,
        target_blob_hashes={"src/auth.py": "e" * 40},
        proposals=proposals,
        generator=MODEL_INVOCATION,
        generator_version="1.0.0",
    )

    assert len(candidates) == 2
    assert len({candidate.diff.content_hash for candidate in candidates}) == 2
    assert all(candidate.changed_files == ("src/auth.py",) for candidate in candidates)

    with pytest.raises(ValueError, match="accepted"):
        service.synthesize(
            issue=ISSUE.model_copy(update={"status": IssueStatus.GROUNDED}),
            context_pack=CONTEXT_PACK,
            base_sha="c" * 40,
            target_blob_hashes={"src/auth.py": "e" * 40},
            proposals=proposals,
            generator=MODEL_INVOCATION,
            generator_version="1.0.0",
        )


def test_synthesis_rejects_test_changes_and_path_escape(tmp_path: Path) -> None:
    service = PatchSynthesisService(LocalArtifactStore(tmp_path / "artifacts"))
    for path in ("tests/test_auth.py", "../outside.py"):
        malicious = DIFF.replace("src/auth.py", path)
        with pytest.raises((ValueError, ValidationError)):
            service.synthesize(
                issue=ACCEPTED_ISSUE,
                context_pack=CONTEXT_PACK,
                base_sha="c" * 40,
                target_blob_hashes={path: "e" * 40},
                proposals=(
                    PatchProposal(diff=malicious, intent="Bad.", hypothesis="Bad."),
                    PatchProposal(diff=malicious + "\n", intent="Bad 2.", hypothesis="Bad 2."),
                ),
                generator=MODEL_INVOCATION,
                generator_version="1.0.0",
            )
