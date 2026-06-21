from pathlib import Path

from codereview_mas_verification import WorktreeManager

from tests.helpers.git_fixture import create_pr_repository

FIXTURE = Path("tests/fixtures/python_pr/defect")


def test_each_candidate_has_an_independent_cleaned_worktree(tmp_path: Path) -> None:
    repository, base_sha, _ = create_pr_repository(tmp_path / "source", FIXTURE)
    manager = WorktreeManager(repository, tmp_path / "worktrees")

    with manager.allocate("candidate-a", base_sha) as first:
        with manager.allocate("candidate-b", base_sha) as second:
            assert first != second
            (first / "candidate-only.txt").write_text("a", encoding="utf-8")
            assert not (second / "candidate-only.txt").exists()
            assert len(manager.active_worktrees()) == 2

    assert manager.active_worktrees() == ()
    assert tuple((tmp_path / "worktrees").iterdir()) == ()
