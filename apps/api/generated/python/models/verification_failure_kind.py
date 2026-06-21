from typing import Literal

VerificationFailureKind = Literal[
    "budget", "cancelled", "flaky", "infrastructure", "patch", "security", "test"
]

VERIFICATION_FAILURE_KIND_VALUES: set[VerificationFailureKind] = {
    "budget",
    "cancelled",
    "flaky",
    "infrastructure",
    "patch",
    "security",
    "test",
}


def check_verification_failure_kind(value: str) -> VerificationFailureKind:
    if value in VERIFICATION_FAILURE_KIND_VALUES:
        return value
    raise TypeError(
        f"Unexpected value {value!r}. Expected one of {VERIFICATION_FAILURE_KIND_VALUES!r}"
    )
