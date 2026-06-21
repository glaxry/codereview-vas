# Contracts Package Instructions

## Scope

This directory owns public wire and domain contracts. Changes here can affect every producer, consumer, database projection, API client, and replay tool.

## Rules

- Pydantic source models and checked-in JSON Schemas must remain synchronized.
- Avoid `Any`, anonymous dictionaries, implicit coercion, and unbounded strings or lists.
- Define field descriptions, defaults, ranges, patterns, units, sensitivity, and version metadata.
- Closed enums require explicit unknown-version handling at protocol boundaries.
- Add minimal-valid, full-valid, and invalid Golden JSON for each top-level model.
- Add legal and illegal transition tests for every state machine.
- A breaking wire change requires a new major contract/event version and migration notes.
- Do not change generated schema files by hand.

## Required verification

- `uv run pytest tests/contract -q`
- `uv run python -m tools.export_schemas --check`
- `uv run python -m tools.check_contract_compatibility`
- `uv run mypy packages/contracts`