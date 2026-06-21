from pathlib import Path

import pytest
from codereview_mas_code_intelligence import GitAccessError, SafeGitRepository, parse_commit_range

from tests.helpers.git_fixture import create_pr_repository

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "python_pr"


def test_repository_must_be_under_explicit_allowed_root(tmp_path: Path) -> None:
    repository, _, _ = create_pr_repository(tmp_path / "outside", FIXTURES / "defect")
    allowed = tmp_path / "allowed"
    allowed.mkdir()

    with pytest.raises(GitAccessError, match="outside configured roots"):
        SafeGitRepository(repository, allowed_roots=(allowed,))


@pytest.mark.parametrize(
    "value",
    ["HEAD...main", "HEAD", "HEAD..", "-main..HEAD", "HEAD^{tree}..main", "HEAD@{1}..main"],
)
def test_commit_range_rejects_ambiguous_or_dangerous_syntax(value: str) -> None:
    with pytest.raises(GitAccessError):
        parse_commit_range(value)


def test_file_access_rejects_traversal_and_unresolved_refs(tmp_path: Path) -> None:
    path, base_sha, _ = create_pr_repository(tmp_path, FIXTURES / "defect")
    repository = SafeGitRepository(path, allowed_roots=(tmp_path,))

    with pytest.raises(GitAccessError):
        repository.read_file(base_sha, "../.env", max_bytes=100)
    with pytest.raises(GitAccessError):
        repository.read_file("HEAD", "src/auth.py", max_bytes=100)
