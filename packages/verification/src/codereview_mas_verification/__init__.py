"""Python-only Phase 2 verification primitives."""

from .coverage import compute_diff_coverage, parse_changed_lines
from .deep_checks import (
    DifferentialResult,
    FlakyClassification,
    FlakyResult,
    MutationBudget,
    MutationResult,
    PropertyCase,
    PropertyResult,
    classify_flaky,
    generate_touched_line_mutants,
    is_supported_pure_function,
    run_differential_cases,
    run_property_cases,
    run_touched_line_mutation,
)
from .phase3 import NamedFlakyResult, Phase3Evidence, Phase3PolicyGate
from .python_adapter import PythonLanguageAdapter, ToolVersions
from .sandbox import (
    CommandExecution,
    DependencyPolicyDenied,
    DependencyPreparePolicy,
    DockerSandbox,
    LocalSandbox,
    Sandbox,
)
from .verifier import BaselineResult, Phase2Verifier, RegressionTest
from .worktrees import WorktreeError, WorktreeManager

__all__ = [
    "BaselineResult",
    "CommandExecution",
    "DependencyPolicyDenied",
    "DependencyPreparePolicy",
    "DifferentialResult",
    "DockerSandbox",
    "FlakyClassification",
    "FlakyResult",
    "LocalSandbox",
    "MutationBudget",
    "MutationResult",
    "NamedFlakyResult",
    "Phase2Verifier",
    "Phase3Evidence",
    "Phase3PolicyGate",
    "PropertyCase",
    "PropertyResult",
    "PythonLanguageAdapter",
    "RegressionTest",
    "Sandbox",
    "ToolVersions",
    "WorktreeError",
    "WorktreeManager",
    "classify_flaky",
    "compute_diff_coverage",
    "generate_touched_line_mutants",
    "is_supported_pure_function",
    "parse_changed_lines",
    "run_differential_cases",
    "run_property_cases",
    "run_touched_line_mutation",
]
