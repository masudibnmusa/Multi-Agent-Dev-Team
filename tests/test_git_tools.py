import pytest

from team.tools import git_tools as g


def test_fresh_workspace(tmp_path):
    assert g.init_repo(tmp_path / "ws") == "main"
    assert (tmp_path / "ws" / ".gitignore").exists()


def test_init_refuses_to_modify_nonempty_nongit_directory(tmp_path):
    ignore = tmp_path / ".gitignore"
    ignore.write_text("existing-rule\n")
    with pytest.raises(g.GitError, match="not empty"):
        g.init_repo(tmp_path)
    assert ignore.read_text() == "existing-rule\n"
    assert not (tmp_path / ".git").exists()


def test_existing_repo_guards(tmp_path):
    g.init_repo(tmp_path)
    (tmp_path / ".gitignore").unlink()
    g.commit_all(tmp_path, "drop gitignore")
    assert g.init_repo(tmp_path) == "main"          # clean repo: accepted, untouched
    assert not (tmp_path / ".gitignore").exists()

    (tmp_path / "mine.txt").write_text("user work")
    with pytest.raises(g.GitError, match="uncommitted"):
        g.init_repo(tmp_path)
    (tmp_path / "mine.txt").unlink()

    g.checkout(tmp_path, g.head_sha(tmp_path))       # detach
    with pytest.raises(g.GitError, match="detached"):
        g.init_repo(tmp_path)


def test_create_branch_refuses_to_reset_existing_branch(tmp_path):
    g.init_repo(tmp_path)
    g.create_branch(tmp_path, "task/existing", "main")
    (tmp_path / "work.txt").write_text("previous run")
    g.commit_all(tmp_path, "Previous run")
    previous = g.head_sha(tmp_path)
    with pytest.raises(g.GitError):
        g.create_branch(tmp_path, "task/existing", "main")
    assert g.head_sha(tmp_path) == previous
