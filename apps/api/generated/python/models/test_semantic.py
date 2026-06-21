from typing import Literal

TestSemantic = Literal["fail_to_pass", "new_behavior", "pass_to_pass"]

TEST_SEMANTIC_VALUES: set[TestSemantic] = {
    "fail_to_pass",
    "new_behavior",
    "pass_to_pass",
}


def check_test_semantic(value: str) -> TestSemantic:
    if value in TEST_SEMANTIC_VALUES:
        return value
    raise TypeError(f"Unexpected value {value!r}. Expected one of {TEST_SEMANTIC_VALUES!r}")
