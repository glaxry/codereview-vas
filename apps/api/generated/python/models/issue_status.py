from typing import Literal

IssueStatus = Literal["accepted", "fixed", "grounded", "human_review", "hypothesis", "rejected"]

ISSUE_STATUS_VALUES: set[IssueStatus] = {
    "accepted",
    "fixed",
    "grounded",
    "human_review",
    "hypothesis",
    "rejected",
}


def check_issue_status(value: str) -> IssueStatus:
    if value in ISSUE_STATUS_VALUES:
        return value
    raise TypeError(f"Unexpected value {value!r}. Expected one of {ISSUE_STATUS_VALUES!r}")
