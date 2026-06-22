"""Local fault-injection evidence without external side effects."""

import time
from collections.abc import Callable
from datetime import UTC, datetime
from enum import StrEnum

from codereview_mas_contracts.base import NonEmptyText, StrictModel, UtcDatetime
from pydantic import Field


class FaultScenario(StrEnum):
    WORKER_CRASH = "worker_crash"
    MESSAGE_BACKLOG = "message_backlog"
    POSTGRESQL_OUTAGE = "postgresql_outage"
    ARTIFACT_OUTAGE = "artifact_outage"
    BAD_PROMPT_MODEL = "bad_prompt_model"
    SANDBOX_IMAGE_VULNERABILITY = "sandbox_image_vulnerability"


class DrillStatus(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    INCONCLUSIVE = "inconclusive"


class DrillResult(StrictModel):
    scenario: FaultScenario
    status: DrillStatus
    hypothesis: NonEmptyText
    expected: NonEmptyText
    observed: NonEmptyText
    recovery_ms: int = Field(ge=0)
    started_at: UtcDatetime
    action_items: tuple[NonEmptyText, ...] = ()


def run_drill(
    *,
    scenario: FaultScenario,
    hypothesis: str,
    expected: str,
    inject: Callable[[], None],
    verify: Callable[[], bool],
    recover: Callable[[], None],
) -> DrillResult:
    started_at = datetime.now(UTC)
    started = time.monotonic()
    try:
        inject()
        passed = verify()
        observed = "expected boundary observed" if passed else "expected boundary not observed"
        status = DrillStatus.PASS if passed else DrillStatus.FAIL
    except Exception as error:
        observed = f"fixture injection error: {type(error).__name__}"
        status = DrillStatus.INCONCLUSIVE
    finally:
        recover()
    return DrillResult(
        scenario=scenario,
        status=status,
        hypothesis=hypothesis,
        expected=expected,
        observed=observed,
        recovery_ms=int((time.monotonic() - started) * 1000),
        started_at=started_at,
        action_items=(
            "retain this scenario in the release regression matrix"
            if status is DrillStatus.PASS
            else "review drill failure evidence",
        ),
    )
