import pytest
from pydantic import ValidationError

from evals.full_flow import OnlinePatchOutput, OnlinePatchProposal
from tools.run_online_full_flow_eval import _canonical_diff


def _proposal(source: str) -> OnlinePatchProposal:
    return OnlinePatchProposal(
        replacement_source=source,
        intent="Restore the rejected-input invariant.",
        hypothesis="The trusted regression will pass after this change.",
    )


def test_online_patch_output_requires_two_distinct_proposals() -> None:
    first = _proposal("def divide(a, b):\n    return a / b\n")
    second = _proposal(
        "def divide(a, b):\n    if b == 0:\n        raise ValueError\n    return a / b\n"
    )
    output = OnlinePatchOutput(proposals=(first, second))
    assert len(output.proposals) == 2
    with pytest.raises(ValidationError, match="distinct"):
        OnlinePatchOutput(proposals=(first, first))


def test_model_source_is_converted_to_a_canonical_single_file_diff() -> None:
    diff = _canonical_diff(
        "src/calc.py",
        "def value():\n    return 0\n",
        "def value():\n    return 1\n",
    )
    assert diff.startswith("diff --git a/src/calc.py b/src/calc.py\n")
    assert "--- a/src/calc.py\n+++ b/src/calc.py\n" in diff
    assert "-    return 0\n+    return 1\n" in diff
