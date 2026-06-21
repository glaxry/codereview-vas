from typing import Literal

IssueCategory = Literal[
    "concurrency", "correctness", "maintainability", "performance", "reliability", "security"
]

ISSUE_CATEGORY_VALUES: set[IssueCategory] = {
    "concurrency",
    "correctness",
    "maintainability",
    "performance",
    "reliability",
    "security",
}


def check_issue_category(value: str) -> IssueCategory:
    if value in ISSUE_CATEGORY_VALUES:
        return value
    raise TypeError(f"Unexpected value {value!r}. Expected one of {ISSUE_CATEGORY_VALUES!r}")
