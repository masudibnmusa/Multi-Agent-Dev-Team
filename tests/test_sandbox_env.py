from pathlib import Path

from evaluation.benchmark_features import FEATURES, run_hidden_tests
from team.sandbox.docker_manager import DockerManager, ExecResult, local_env


def test_local_env_drops_unlisted_variables(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-secret")
    monkeypatch.setenv("DATABASE_URL", "private")
    env = local_env(Path("/ws"))
    assert "ANTHROPIC_API_KEY" not in env
    assert "DATABASE_URL" not in env
    assert env["PYTHONPATH"].startswith("/ws")


def test_docker_command_times_itself_out(monkeypatch, tmp_path):
    import subprocess

    seen = {}

    def fake_run(cmd, **kw):
        seen["cmd"], seen["timeout"] = cmd, kw["timeout"]
        return subprocess.CompletedProcess(cmd, 124, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    result = DockerManager(timeout=10, use_docker=True).run(tmp_path, ["python", "-m", "pytest"])
    i = seen["cmd"].index("team-sandbox:latest")
    assert seen["cmd"][i + 1:i + 4] == ["timeout", "--kill-after=5", "10"]
    assert seen["timeout"] > 10
    assert result.timed_out


def test_hidden_tests_use_the_configured_sandbox(tmp_path, monkeypatch):
    sandbox = DockerManager(use_docker=True)
    existing = tmp_path / "_hidden_tests"
    existing.mkdir()
    (existing / "keep.txt").write_text("keep this")
    used = []

    def run(workspace, command):
        assert workspace == tmp_path
        assert command[:3] == ["python", "-m", "pytest"]
        generated = workspace / command[-1]
        assert (generated / "test_hidden.py").is_file()
        used.append(generated)
        return ExecResult(0, "", "")

    monkeypatch.setattr(sandbox, "run", run)
    assert run_hidden_tests(FEATURES[0], tmp_path, sandbox)
    assert not used[0].exists()
    assert (existing / "keep.txt").read_text() == "keep this"
