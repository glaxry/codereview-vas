from codereview_mas_verification import compute_diff_coverage, parse_changed_lines

DIFF = """diff --git a/src/calc.py b/src/calc.py
index 1111111..2222222 100644
--- a/src/calc.py
+++ b/src/calc.py
@@ -1,3 +1,5 @@
 def divide(a, b):
+    if b == 0:
+        raise ValueError("zero")
     return a / b
"""


def test_diff_coverage_intersects_changed_lines_and_branches() -> None:
    changed = parse_changed_lines(DIFF)
    coverage = compute_diff_coverage(
        changed,
        {
            "files": {
                "src/calc.py": {
                    "executed_lines": [1, 2, 3, 4, 5],
                    "missing_lines": [],
                    "executed_branches": [[2, 3]],
                    "missing_branches": [[2, 5]],
                    "summary": {"percent_covered": 90.0},
                }
            },
            "totals": {"percent_covered": 90.0},
        },
        baseline_total=0.80,
    )

    assert changed == {"src/calc.py": frozenset({2, 3})}
    assert coverage.changed_lines == 2
    assert coverage.diff_line_coverage == 1.0
    assert coverage.changed_branches == 2
    assert coverage.diff_branch_coverage == 0.5
    assert coverage.total_coverage_delta == 0.1
