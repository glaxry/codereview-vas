"""Safe Git and bounded Python change intelligence."""

from .analysis import AnalysisLimits, AnalysisResult, ContextSource, analyze_python_changes
from .git import GitAccessError, SafeGitRepository, parse_commit_range

__all__ = [
    "AnalysisLimits",
    "AnalysisResult",
    "ContextSource",
    "GitAccessError",
    "SafeGitRepository",
    "analyze_python_changes",
    "parse_commit_range",
]
