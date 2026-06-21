from typing import Literal

VerificationDecision = Literal["budget_exhausted", "fail", "human_review", "inconclusive", "pass"]

VERIFICATION_DECISION_VALUES: set[VerificationDecision] = {
    "budget_exhausted",
    "fail",
    "human_review",
    "inconclusive",
    "pass",
}


def check_verification_decision(value: str) -> VerificationDecision:
    if value in VERIFICATION_DECISION_VALUES:
        return value
    raise TypeError(f"Unexpected value {value!r}. Expected one of {VERIFICATION_DECISION_VALUES!r}")
