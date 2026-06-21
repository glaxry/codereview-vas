"""Safe Git and bounded Python change intelligence."""

from .analysis import AnalysisLimits, AnalysisResult, ContextSource, analyze_python_changes
from .git import GitAccessError, SafeGitRepository, parse_commit_range
from .index import (
    IncrementalPythonIndexer,
    IndexBuildError,
    IndexedCallEdge,
    IndexedSymbol,
    IndexGeneration,
)

__all__ = [
    "AnalysisLimits",
    "AnalysisResult",
    "ContextSource",
    "GitAccessError",
    "IncrementalPythonIndexer",
    "IndexBuildError",
    "IndexGeneration",
    "IndexedCallEdge",
    "IndexedSymbol",
    "SafeGitRepository",
    "analyze_python_changes",
    "parse_commit_range",
]
