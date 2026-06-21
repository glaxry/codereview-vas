from typing import Literal

CheckKind = Literal[
    "build",
    "coverage",
    "dependency_scan",
    "diff_coverage",
    "differential_test",
    "existing_tests",
    "flaky_rerun",
    "patch_apply",
    "property_test",
    "regression_tests",
    "sbom",
    "secret_scan",
    "static_analysis",
    "static_security",
    "syntax",
    "touched_mutation",
]

CHECK_KIND_VALUES: set[CheckKind] = {
    "build",
    "coverage",
    "dependency_scan",
    "diff_coverage",
    "differential_test",
    "existing_tests",
    "flaky_rerun",
    "patch_apply",
    "property_test",
    "regression_tests",
    "sbom",
    "secret_scan",
    "static_analysis",
    "static_security",
    "syntax",
    "touched_mutation",
}


def check_check_kind(value: str) -> CheckKind:
    if value in CHECK_KIND_VALUES:
        return value
    raise TypeError(f"Unexpected value {value!r}. Expected one of {CHECK_KIND_VALUES!r}")
