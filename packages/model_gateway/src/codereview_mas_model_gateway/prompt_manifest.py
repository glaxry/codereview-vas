"""Strict Prompt manifest models and repository reference validation."""

import hashlib
from enum import StrEnum
from pathlib import Path
from typing import Annotated, cast

import yaml
from codereview_mas_contracts.base import SemVer, Sha256Digest, ShortText, StrictModel
from pydantic import Field, StringConstraints, field_validator

RelativePath = Annotated[str, StringConstraints(min_length=1, max_length=4096)]
PromptId = Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9.-]{2,127}$")]


class PromptStatus(StrEnum):
    DRAFT = "draft"
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    ARCHIVED = "archived"


class PromptEntry(StrictModel):
    prompt_id: PromptId
    version: SemVer
    owner: ShortText
    input_schema: RelativePath
    output_schema: RelativePath
    template: RelativePath
    template_hash: Sha256Digest
    compatible_model_profiles: tuple[ShortText, ...] = Field(min_length=1, max_length=32)
    eval_suite: RelativePath
    status: PromptStatus

    @field_validator("input_schema", "output_schema", "template", "eval_suite")
    @classmethod
    def require_safe_relative_path(cls, value: str) -> str:
        path = Path(value)
        if path.is_absolute() or path.drive or ".." in path.parts:
            raise ValueError("manifest paths must be repository-relative and traversal-free")
        return value


class PromptManifest(StrictModel):
    manifest_version: SemVer
    prompts: tuple[PromptEntry, ...] = Field(min_length=1)

    def resolve(self, prompt_id: str, version: str) -> PromptEntry:
        for entry in self.prompts:
            if entry.prompt_id == prompt_id and entry.version == version:
                return entry
        raise LookupError(f"retained Prompt not found: {prompt_id}@{version}")

    def assign_active(self, prompt_id: str, task_key: str) -> PromptEntry:
        """Choose an active compatible version by stable task hash."""

        candidates = tuple(
            entry
            for entry in self.prompts
            if entry.prompt_id == prompt_id and entry.status is PromptStatus.ACTIVE
        )
        if not candidates:
            raise LookupError(f"no active Prompt: {prompt_id}")
        ordered = tuple(sorted(candidates, key=lambda item: item.version))
        bucket = int.from_bytes(hashlib.sha256(task_key.encode()).digest()[:8]) % len(ordered)
        return ordered[bucket]


def load_prompt_manifest(path: Path) -> PromptManifest:
    payload = cast(object, yaml.safe_load(path.read_text(encoding="utf-8")))
    return PromptManifest.model_validate(payload)


def validate_prompt_manifest(manifest: PromptManifest, repository_root: Path) -> tuple[str, ...]:
    root = repository_root.resolve()
    failures: list[str] = []
    seen: set[tuple[str, str]] = set()
    required_markers = (
        "<system-policy>",
        "<developer-workflow>",
        "<trusted-tool-facts>",
        "<untrusted-repository-content>",
        "<untrusted-user-pr-text>",
    )

    for entry in manifest.prompts:
        key = (entry.prompt_id, entry.version)
        if key in seen:
            failures.append(f"duplicate prompt version: {entry.prompt_id}@{entry.version}")
        seen.add(key)

        referenced = (entry.input_schema, entry.output_schema, entry.template, entry.eval_suite)
        for relative_path in referenced:
            candidate = (root / relative_path).resolve()
            if not candidate.is_relative_to(root):
                failures.append(f"{entry.prompt_id}: path escapes repository: {relative_path}")
            elif not candidate.is_file():
                failures.append(f"{entry.prompt_id}: missing reference: {relative_path}")

        template_path = root / entry.template
        if not template_path.is_file():
            continue
        template_bytes = template_path.read_bytes()
        digest = "sha256:" + hashlib.sha256(template_bytes).hexdigest()
        if digest != entry.template_hash:
            failures.append(f"{entry.prompt_id}: template hash mismatch")
        template_text = template_bytes.decode("utf-8")
        for marker in required_markers:
            if marker not in template_text:
                failures.append(f"{entry.prompt_id}: missing trust boundary marker {marker}")

    return tuple(failures)
