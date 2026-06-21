from typing import Literal

ArtifactKind = Literal[
    "code_snapshot", "context_pack", "patch", "report", "tool_output", "verification"
]

ARTIFACT_KIND_VALUES: set[ArtifactKind] = {
    "code_snapshot",
    "context_pack",
    "patch",
    "report",
    "tool_output",
    "verification",
}


def check_artifact_kind(value: str) -> ArtifactKind:
    if value in ARTIFACT_KIND_VALUES:
        return value
    raise TypeError(f"Unexpected value {value!r}. Expected one of {ARTIFACT_KIND_VALUES!r}")
