"""Deterministic, bounded Phase 3 mutation, property, differential and flaky checks."""

from __future__ import annotations

import ast
import copy
import time
from collections.abc import Callable, Sequence
from enum import StrEnum
from typing import cast

from codereview_mas_contracts.base import NonEmptyText, StrictModel
from codereview_mas_contracts.enums import CheckStatus
from pydantic import Field, model_validator

Scalar = int | float | str | bool | None


class MutationBudget(StrictModel):
    max_mutants: int = Field(default=20, ge=1, le=200)
    wall_time_ms: int = Field(default=30_000, ge=1, le=300_000)


class MutationResult(StrictModel):
    generated: int = Field(ge=0)
    killed: int = Field(ge=0)
    survived: int = Field(ge=0)
    score: float = Field(ge=0.0, le=1.0)
    budget_exhausted: bool

    @model_validator(mode="after")
    def validate_counts(self) -> MutationResult:
        if self.killed + self.survived != self.generated:
            raise ValueError("mutation counts must add up")
        expected = self.killed / self.generated if self.generated else 0.0
        if abs(self.score - expected) > 1e-9:
            raise ValueError("mutation score must equal killed/generated")
        return self


class PropertyCase(StrictModel):
    case_id: NonEmptyText
    inputs: tuple[Scalar, ...]


class PropertyResult(StrictModel):
    executed: int = Field(ge=0)
    failed_case_ids: tuple[NonEmptyText, ...]

    @property
    def passed(self) -> bool:
        return not self.failed_case_ids


class DifferentialResult(StrictModel):
    executed: int = Field(ge=0)
    unexpected_difference_ids: tuple[NonEmptyText, ...]
    allowed_difference_ids: tuple[NonEmptyText, ...]

    @property
    def passed(self) -> bool:
        return not self.unexpected_difference_ids


class FlakyClassification(StrEnum):
    STABLE_PASS = "stable_pass"
    STABLE_FAIL = "stable_fail"
    SUSPECTED_FLAKY = "suspected_flaky"
    INCONCLUSIVE = "inconclusive"


class FlakyResult(StrictModel):
    classification: FlakyClassification
    attempts: tuple[CheckStatus, ...]


_OPERATOR_MUTATIONS: dict[type[ast.AST], type[ast.AST]] = {
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.Lt: ast.GtE,
    ast.GtE: ast.Lt,
    ast.Gt: ast.LtE,
    ast.LtE: ast.Gt,
    ast.Add: ast.Sub,
    ast.Sub: ast.Add,
    ast.And: ast.Or,
    ast.Or: ast.And,
}


class _MutationPoint(StrictModel):
    line: int = Field(ge=1)
    column: int = Field(ge=0)
    node_type: NonEmptyText


class _SingleMutation(ast.NodeTransformer):
    def __init__(self, point: _MutationPoint) -> None:
        self._point = point
        self.changed = False

    def generic_visit(self, node: ast.AST) -> ast.AST:
        node = super().generic_visit(node)
        if self.changed:
            return node
        line = getattr(node, "lineno", -1)
        column = getattr(node, "col_offset", -1)
        if (
            line == self._point.line
            and column == self._point.column
            and type(node).__name__ == self._point.node_type
        ):
            mutated = self._mutate_node(node)
            if mutated is not None:
                self.changed = True
                return ast.copy_location(mutated, node)
        return node

    @staticmethod
    def _mutate_node(node: ast.AST) -> ast.AST | None:
        if isinstance(node, ast.Compare) and node.ops:
            replacement = _OPERATOR_MUTATIONS.get(type(node.ops[0]))
            if replacement is not None:
                return ast.Compare(
                    left=node.left,
                    ops=[cast(ast.cmpop, replacement()), *node.ops[1:]],
                    comparators=node.comparators,
                )
        if isinstance(node, ast.BinOp):
            replacement = _OPERATOR_MUTATIONS.get(type(node.op))
            if replacement is not None:
                return ast.BinOp(
                    left=node.left,
                    op=cast(ast.operator, replacement()),
                    right=node.right,
                )
        if isinstance(node, ast.BoolOp):
            replacement = _OPERATOR_MUTATIONS.get(type(node.op))
            if replacement is not None:
                return ast.BoolOp(op=cast(ast.boolop, replacement()), values=node.values)
        if isinstance(node, ast.Constant) and isinstance(node.value, bool):
            return ast.Constant(value=not node.value)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return ast.Constant(value=1 if node.value == 0 else 0)
        return None


def _mutation_points(tree: ast.AST, touched_lines: frozenset[int]) -> tuple[_MutationPoint, ...]:
    points: list[_MutationPoint] = []
    for node in ast.walk(tree):
        line = getattr(node, "lineno", -1)
        if line not in touched_lines:
            continue
        if (
            (
                isinstance(node, ast.Compare)
                and node.ops
                and type(node.ops[0]) in _OPERATOR_MUTATIONS
            )
            or (isinstance(node, ast.BinOp) and type(node.op) in _OPERATOR_MUTATIONS)
            or (isinstance(node, ast.BoolOp) and type(node.op) in _OPERATOR_MUTATIONS)
            or (isinstance(node, ast.Constant) and isinstance(node.value, (bool, int, float)))
        ):
            points.append(
                _MutationPoint(
                    line=line,
                    column=getattr(node, "col_offset", 0),
                    node_type=type(node).__name__,
                )
            )
    return tuple(sorted(points, key=lambda point: (point.line, point.column, point.node_type)))


def generate_touched_line_mutants(
    source: str,
    touched_lines: frozenset[int],
    *,
    max_mutants: int,
) -> tuple[str, ...]:
    """Generate deterministic AST mutants only at touched source lines."""

    tree = ast.parse(source)
    mutants: list[str] = []
    for point in _mutation_points(tree, touched_lines)[:max_mutants]:
        candidate = copy.deepcopy(tree)
        transformer = _SingleMutation(point)
        transformed = transformer.visit(candidate)
        if not transformer.changed:
            continue
        ast.fix_missing_locations(transformed)
        mutants.append(ast.unparse(transformed) + "\n")
    return tuple(mutants)


def run_touched_line_mutation(
    source: str,
    touched_lines: frozenset[int],
    *,
    survives: Callable[[str], bool],
    budget: MutationBudget,
) -> MutationResult:
    """Run bounded mutants; ``survives`` must execute tool-backed tests."""

    start = time.monotonic()
    points = _mutation_points(ast.parse(source), touched_lines)
    mutants = generate_touched_line_mutants(
        source,
        touched_lines,
        max_mutants=budget.max_mutants,
    )
    killed = 0
    survived = 0
    exhausted = len(points) > budget.max_mutants
    for mutant in mutants:
        elapsed_ms = int((time.monotonic() - start) * 1_000)
        if elapsed_ms >= budget.wall_time_ms:
            exhausted = True
            break
        if survives(mutant):
            survived += 1
        else:
            killed += 1
    generated = killed + survived
    return MutationResult(
        generated=generated,
        killed=killed,
        survived=survived,
        score=killed / generated if generated else 0.0,
        budget_exhausted=exhausted,
    )


def run_property_cases(
    cases: Sequence[PropertyCase],
    predicate: Callable[[tuple[Scalar, ...]], bool],
    *,
    max_cases: int = 100,
) -> PropertyResult:
    failed: list[str] = []
    selected = tuple(cases[:max_cases])
    for case in selected:
        if not predicate(case.inputs):
            failed.append(case.case_id)
    return PropertyResult(executed=len(selected), failed_case_ids=tuple(failed))


def is_supported_pure_function(source: str, function_name: str) -> bool:
    """Conservatively identify functions eligible for deterministic property checks."""

    tree = ast.parse(source)
    function = next(
        (
            node
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name == function_name
        ),
        None,
    )
    if function is None or isinstance(function, ast.AsyncFunctionDef) or function.decorator_list:
        return False
    forbidden = (
        ast.Await,
        ast.Delete,
        ast.Global,
        ast.Import,
        ast.ImportFrom,
        ast.Nonlocal,
        ast.Raise,
        ast.Try,
        ast.While,
        ast.With,
        ast.Yield,
        ast.YieldFrom,
    )
    allowed_calls = {"abs", "all", "any", "len", "max", "min", "round", "sorted", "sum"}
    for node in ast.walk(function):
        if isinstance(node, forbidden):
            return False
        if isinstance(node, ast.Call) and (
            not isinstance(node.func, ast.Name) or node.func.id not in allowed_calls
        ):
            return False
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else (node.target,)
            if any(not isinstance(target, ast.Name) for target in targets):
                return False
    return True


def run_differential_cases(
    cases: Sequence[PropertyCase],
    old: Callable[[tuple[Scalar, ...]], Scalar],
    new: Callable[[tuple[Scalar, ...]], Scalar],
    *,
    allowed_difference_ids: frozenset[str] = frozenset(),
    max_cases: int = 100,
) -> DifferentialResult:
    unexpected: list[str] = []
    allowed: list[str] = []
    selected = tuple(cases[:max_cases])
    for case in selected:
        if old(case.inputs) == new(case.inputs):
            continue
        if case.case_id in allowed_difference_ids:
            allowed.append(case.case_id)
        else:
            unexpected.append(case.case_id)
    return DifferentialResult(
        executed=len(selected),
        unexpected_difference_ids=tuple(unexpected),
        allowed_difference_ids=tuple(allowed),
    )


def classify_flaky(
    initial: CheckStatus,
    rerun: Callable[[], CheckStatus],
    *,
    max_reruns: int = 2,
    budget_exhausted: Callable[[], bool] = lambda: False,
) -> FlakyResult:
    """Classify test stability; disagreement is never converted to PASS."""

    attempts = [initial]
    for _ in range(max_reruns):
        if budget_exhausted():
            return FlakyResult(
                classification=FlakyClassification.INCONCLUSIVE,
                attempts=tuple(attempts),
            )
        attempts.append(rerun())
    if all(status is CheckStatus.PASSED for status in attempts):
        classification = FlakyClassification.STABLE_PASS
    elif all(status is CheckStatus.FAILED for status in attempts):
        classification = FlakyClassification.STABLE_FAIL
    else:
        classification = FlakyClassification.SUSPECTED_FLAKY
    return FlakyResult(classification=classification, attempts=tuple(attempts))
