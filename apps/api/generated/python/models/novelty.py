from typing import Literal

Novelty = Literal["introduced", "pre_existing", "unknown"]

NOVELTY_VALUES: set[Novelty] = {
    "introduced",
    "pre_existing",
    "unknown",
}


def check_novelty(value: str) -> Novelty:
    if value in NOVELTY_VALUES:
        return value
    raise TypeError(f"Unexpected value {value!r}. Expected one of {NOVELTY_VALUES!r}")
