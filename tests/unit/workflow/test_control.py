from datetime import UTC, datetime, timedelta

import pytest
from codereview_mas_workflow import (
    DeadlineExceededError,
    ExecutionControl,
    LateResultError,
    LeaseExpiredError,
    ReviewCancelledError,
    WorkerLease,
)


def test_cancellation_and_deadline_are_checked_before_side_effects() -> None:
    now = datetime(2026, 6, 20, 10, 0, tzinfo=UTC)
    cancelled = ExecutionControl(deadline=now + timedelta(minutes=1), now=lambda: now)
    cancelled.cancel()
    with pytest.raises(ReviewCancelledError):
        cancelled.checkpoint()

    expired = ExecutionControl(deadline=now, now=lambda: now)
    with pytest.raises(DeadlineExceededError):
        expired.checkpoint()


def test_heartbeat_expiry_rejects_late_result() -> None:
    clock = [datetime(2026, 6, 20, 10, 0, tzinfo=UTC)]
    lease = WorkerLease(timeout_seconds=10, now=lambda: clock[0], last_heartbeat=clock[0])
    clock[0] += timedelta(seconds=10)

    with pytest.raises(LeaseExpiredError):
        lease.accept_result()
    with pytest.raises(LateResultError):
        lease.accept_result()


def test_completed_lease_rejects_duplicate_result() -> None:
    now = datetime(2026, 6, 20, 10, 0, tzinfo=UTC)
    lease = WorkerLease(timeout_seconds=10, now=lambda: now, last_heartbeat=now)
    lease.accept_result()

    with pytest.raises(LateResultError):
        lease.accept_result()
