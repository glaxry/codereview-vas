import pytest
from codereview_mas_contracts.enums import JudgementDecision
from codereview_mas_contracts.phase1 import ContextBudget, IssueJudgement
from pydantic import ValidationError

from tools.sample_contracts import JUDGEMENT


def test_context_budget_cannot_report_usage_above_limit() -> None:
    with pytest.raises(ValidationError, match="used_bytes exceeds max_bytes"):
        ContextBudget(
            max_items=1,
            max_symbols=1,
            max_graph_depth=0,
            max_bytes=10,
            max_estimated_tokens=10,
            used_bytes=11,
            used_estimated_tokens=2,
            truncated=True,
        )


def test_issue_judge_cannot_accept_ungrounded_hypothesis() -> None:
    payload = JUDGEMENT.model_dump(mode="json")
    payload["grounded"] = False
    payload["issue"] = None

    with pytest.raises(ValidationError, match="accepted judgements require a grounded issue"):
        IssueJudgement.model_validate(payload)


def test_rejected_judgement_cannot_smuggle_a_published_issue() -> None:
    payload = JUDGEMENT.model_dump(mode="json")
    payload["decision"] = JudgementDecision.REJECTED

    with pytest.raises(ValidationError, match="accepted judgements require a grounded issue"):
        IssueJudgement.model_validate(payload)
