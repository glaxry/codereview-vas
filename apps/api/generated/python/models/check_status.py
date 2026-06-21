from typing import Literal

CheckStatus = Literal["error", "failed", "passed", "skipped", "suspected_flaky"]

CHECK_STATUS_VALUES: set[CheckStatus] = {
    "error",
    "failed",
    "passed",
    "skipped",
    "suspected_flaky",
}


def check_check_status(value: str) -> CheckStatus:
    if value in CHECK_STATUS_VALUES:
        return value
    raise TypeError(f"Unexpected value {value!r}. Expected one of {CHECK_STATUS_VALUES!r}")
