from typing import Literal

CheckStatus = Literal["error", "failed", "passed", "skipped"]

CHECK_STATUS_VALUES: set[CheckStatus] = {
    "error",
    "failed",
    "passed",
    "skipped",
}


def check_check_status(value: str) -> CheckStatus:
    if value in CHECK_STATUS_VALUES:
        return value
    raise TypeError(f"Unexpected value {value!r}. Expected one of {CHECK_STATUS_VALUES!r}")
