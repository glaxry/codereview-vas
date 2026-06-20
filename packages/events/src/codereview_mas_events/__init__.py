"""Event compatibility, persistence, and replay for CodeReview-MAS."""

from .compatibility import check_backward_compatible
from .decoding import decode_event
from .replay import replay_task_projection
from .store import append_event

__version__ = "1.0.0"

__all__ = [
    "append_event",
    "check_backward_compatible",
    "decode_event",
    "replay_task_projection",
]
