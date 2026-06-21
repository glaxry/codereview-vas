"""Changed-line and changed-branch coverage from coverage.py JSON facts."""

from collections.abc import Mapping
from decimal import ROUND_HALF_UP, Decimal
from typing import cast

from codereview_mas_contracts import CoverageDelta

ChangedLines = dict[str, frozenset[int]]


def parse_changed_lines(diff: str) -> ChangedLines:
    result: dict[str, set[int]] = {}
    current: str | None = None
    new_line = 0
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current = line[6:]
            result.setdefault(current, set())
        elif line.startswith("@@ "):
            marker = line.split("+", 1)[1].split(" ", 1)[0]
            new_line = int(marker.split(",", 1)[0])
        elif current is not None and line.startswith("+") and not line.startswith("+++"):
            result[current].add(new_line)
            new_line += 1
        elif current is not None and line.startswith("-") and not line.startswith("---"):
            continue
        elif current is not None and not line.startswith("\\"):
            new_line += 1
    return {path: frozenset(lines) for path, lines in result.items() if lines}


def _ratio(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 1.0
    return float(Decimal(numerator / denominator).quantize(Decimal("0.000001")))


def compute_diff_coverage(
    changed: Mapping[str, frozenset[int]],
    report: Mapping[str, object],
    *,
    baseline_total: float,
) -> CoverageDelta:
    raw_files = cast(Mapping[str, object], report.get("files", {}))
    files = {path.replace("\\", "/"): value for path, value in raw_files.items()}
    total_lines = covered_lines = total_branches = covered_branches = 0
    for path, lines in changed.items():
        file_data = cast(Mapping[str, object], files.get(path, {}))
        executed = set(cast(list[int], file_data.get("executed_lines", [])))
        missing = set(cast(list[int], file_data.get("missing_lines", [])))
        known_lines = executed | missing
        if not lines.issubset(known_lines):
            missing |= lines - known_lines
        total_lines += len(lines)
        covered_lines += len(lines & executed)
        executed_branch_pairs = {
            (pair[0], pair[1])
            for pair in cast(list[list[int]], file_data.get("executed_branches", []))
            if len(pair) == 2 and pair[0] in lines
        }
        missing_branch_pairs = {
            (pair[0], pair[1])
            for pair in cast(list[list[int]], file_data.get("missing_branches", []))
            if len(pair) == 2 and pair[0] in lines
        }
        total_branches += len(executed_branch_pairs | missing_branch_pairs)
        covered_branches += len(executed_branch_pairs)
    if total_lines == 0:
        raise ValueError("diff contains no changed executable lines")
    totals = cast(Mapping[str, object], report.get("totals", {}))
    percent_covered = totals.get("percent_covered", 0.0)
    if not isinstance(percent_covered, int | float):
        raise ValueError("coverage total must be numeric")
    candidate_total = float(percent_covered) / 100.0
    delta = float(
        Decimal(candidate_total - baseline_total).quantize(
            Decimal("0.000001"), rounding=ROUND_HALF_UP
        )
    )
    return CoverageDelta(
        changed_lines=total_lines,
        covered_changed_lines=covered_lines,
        diff_line_coverage=_ratio(covered_lines, total_lines),
        changed_branches=total_branches,
        covered_changed_branches=covered_branches,
        diff_branch_coverage=_ratio(covered_branches, total_branches),
        total_coverage_delta=delta,
    )
