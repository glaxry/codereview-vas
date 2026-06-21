from typing import Literal

Sensitivity = Literal["confidential", "internal", "public", "secret"]

SENSITIVITY_VALUES: set[Sensitivity] = {
    "confidential",
    "internal",
    "public",
    "secret",
}


def check_sensitivity(value: str) -> Sensitivity:
    if value in SENSITIVITY_VALUES:
        return value
    raise TypeError(f"Unexpected value {value!r}. Expected one of {SENSITIVITY_VALUES!r}")
