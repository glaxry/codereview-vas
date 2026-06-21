from typing import Literal

CheckKind = Literal[
    "build",
    "coverage",
    "diff_coverage",
    "existing_tests",
    "patch_apply",
    "regression_tests",
    "static_analysis",
    "syntax",
]

CHECK_KIND_VALUES: set[CheckKind] = {
    "build",
    "coverage",
    "diff_coverage",
    "existing_tests",
    "patch_apply",
    "regression_tests",
    "static_analysis",
    "syntax",
}


def check_check_kind(value: str) -> CheckKind:
    if value in CHECK_KIND_VALUES:
        return value
    raise TypeError(f"Unexpected value {value!r}. Expected one of {CHECK_KIND_VALUES!r}")
