from typing import Literal

EvidenceKind = Literal[
    "advisory", "code", "human_confirmation", "runtime", "static_analysis", "symbol", "test_failure"
]

EVIDENCE_KIND_VALUES: set[EvidenceKind] = {
    "advisory",
    "code",
    "human_confirmation",
    "runtime",
    "static_analysis",
    "symbol",
    "test_failure",
}


def check_evidence_kind(value: str) -> EvidenceKind:
    if value in EVIDENCE_KIND_VALUES:
        return value
    raise TypeError(f"Unexpected value {value!r}. Expected one of {EVIDENCE_KIND_VALUES!r}")
