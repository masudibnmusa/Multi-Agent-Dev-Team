import pytest

from team.main import main


@pytest.mark.parametrize("flag", [["--max-rounds", "0"], ["--budget", "0"], ["--budget", "nan"], ["--budget", "inf"]])
def test_bad_limits_rejected(flag):
    with pytest.raises(SystemExit) as e:
        main(["build", "x", *flag])
    assert e.value.code == 2


def test_timeline_viewer_without_runs(monkeypatch, tmp_path):
    from team.observability import timeline_viewer

    monkeypatch.setattr(timeline_viewer, "ROOT", tmp_path)
    monkeypatch.setattr("sys.argv", ["timeline_viewer"])
    with pytest.raises(SystemExit, match="No runs found"):
        timeline_viewer.main()


def test_repo_flag_requires_an_existing_git_root(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "unused")
    assert main(["build", "request", "--repo", str(tmp_path)]) == 2
    assert "root of an existing Git repository" in capsys.readouterr().err
    assert not (tmp_path / ".git").exists()
