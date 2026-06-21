"""Prompt manifest and structured model gateway boundaries."""

from .gateway import (
    InvocationMetadata,
    InvocationResult,
    ModelBudgetExceededError,
    ModelGateway,
    ModelProfile,
    ProviderRequest,
    ProviderResponse,
    StaticFakeProvider,
    StructuredOutputError,
)
from .prompt_manifest import (
    PromptEntry,
    PromptManifest,
    PromptStatus,
    load_prompt_manifest,
    validate_prompt_manifest,
)

__version__ = "1.0.0"

__all__ = [
    "InvocationMetadata",
    "InvocationResult",
    "ModelBudgetExceededError",
    "ModelGateway",
    "ModelProfile",
    "PromptEntry",
    "PromptManifest",
    "PromptStatus",
    "ProviderRequest",
    "ProviderResponse",
    "StaticFakeProvider",
    "StructuredOutputError",
    "load_prompt_manifest",
    "validate_prompt_manifest",
]
