"""Tenant-scoped, idempotent DLQ administration with immutable audit records."""

from datetime import datetime
from enum import StrEnum

from codereview_mas_contracts.base import (
    IdempotencyKey,
    NonEmptyText,
    ShortText,
    StrictModel,
    UtcDatetime,
)
from codereview_mas_contracts.ids import CommandId, TenantId
from pydantic import Field


class DLQAction(StrEnum):
    INSPECT = "inspect"
    REPLAY = "replay"
    DISCARD = "discard"


class DeadLetter(StrictModel):
    tenant_id: TenantId
    command_id: CommandId
    command_type: ShortText
    payload_artifact_hash: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    failure_code: ShortText
    attempts: int = Field(ge=1)
    enqueued_at: UtcDatetime


class DLQAuditRecord(StrictModel):
    tenant_id: TenantId
    command_id: CommandId
    action: DLQAction
    actor: ShortText
    reason: NonEmptyText
    idempotency_key: IdempotencyKey
    occurred_at: UtcDatetime


class InMemoryDLQ:
    def __init__(self) -> None:
        self._letters: dict[tuple[str, str], DeadLetter] = {}
        self._acted_letters: dict[tuple[str, str], DeadLetter] = {}
        self._audits: list[DLQAuditRecord] = []
        self._actions: dict[tuple[str, str], DLQAuditRecord] = {}

    def enqueue(self, letter: DeadLetter) -> None:
        key = (str(letter.tenant_id), str(letter.command_id))
        existing = self._letters.get(key)
        if existing is not None and existing != letter:
            raise ValueError("dead-letter identity already contains different content")
        self._letters[key] = letter

    def act(
        self,
        *,
        tenant_id: TenantId,
        command_id: CommandId,
        action: DLQAction,
        actor: str,
        reason: str,
        idempotency_key: str,
        now: datetime,
    ) -> DeadLetter:
        action_key = (str(tenant_id), idempotency_key)
        prior = self._actions.get(action_key)
        if prior is not None:
            if prior.command_id != command_id or prior.action is not action:
                raise ValueError("DLQ idempotency key was reused for a different action")
            letter = self._letters.get(
                (str(tenant_id), str(command_id))
            ) or self._acted_letters.get((str(tenant_id), str(command_id)))
            if letter is None:
                raise LookupError("idempotent terminal action has no active letter")
            return letter
        key = (str(tenant_id), str(command_id))
        letter = self._letters.get(key)
        if letter is None:
            raise LookupError("dead letter was not found in tenant scope")
        audit = DLQAuditRecord(
            tenant_id=tenant_id,
            command_id=command_id,
            action=action,
            actor=actor,
            reason=reason,
            idempotency_key=idempotency_key,
            occurred_at=now,
        )
        self._actions[action_key] = audit
        self._audits.append(audit)
        if action in {DLQAction.REPLAY, DLQAction.DISCARD}:
            self._acted_letters[key] = letter
            del self._letters[key]
        return letter

    def inspect(self, tenant_id: TenantId) -> tuple[DeadLetter, ...]:
        return tuple(
            letter for (scope, _), letter in self._letters.items() if scope == str(tenant_id)
        )

    def audits(self, tenant_id: TenantId) -> tuple[DLQAuditRecord, ...]:
        return tuple(record for record in self._audits if record.tenant_id == tenant_id)
