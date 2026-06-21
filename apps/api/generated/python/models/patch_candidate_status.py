from typing import Literal

PatchCandidateStatus = Literal[
    "proposed", "rejected", "superseded", "verification_pending", "verified"
]

PATCH_CANDIDATE_STATUS_VALUES: set[PatchCandidateStatus] = {
    "proposed",
    "rejected",
    "superseded",
    "verification_pending",
    "verified",
}


def check_patch_candidate_status(value: str) -> PatchCandidateStatus:
    if value in PATCH_CANDIDATE_STATUS_VALUES:
        return value
    raise TypeError(
        f"Unexpected value {value!r}. Expected one of {PATCH_CANDIDATE_STATUS_VALUES!r}"
    )
