from unittest.mock import patch

import pytest

from team.config import Config
from team.orchestrator.orchestrator import Orchestrator
from team.tools.git_tools import GitError
from team.tools.test_runner import TestRun


@pytest.mark.parametrize("operation", ["checkout", "final_patch"])
def test_run_writes_report_and_cost_after_finalization_error(tmp_path, monkeypatch, operation):
    monkeypatch.setattr("team.orchestrator.orchestrator.LLMClient", lambda *args: None)
    config = Config(workspace_dir=tmp_path / "workspaces", runs_dir=tmp_path / "runs", use_docker=False)
    orchestrator = Orchestrator(config, run_id="test")
    monkeypatch.setattr("team.orchestrator.orchestrator.run_tests", lambda *args: TestRun(True, "passed", "", 0))
    with (
        patch.object(orchestrator.planner, "plan", side_effect=RuntimeError("original failure")),
        patch(f"team.orchestrator.orchestrator.git_tools.{operation}", side_effect=GitError("cleanup failed")),
    ):
        summary = orchestrator.run("test request")

    assert not summary.success
    assert "original failure" in summary.stopped_reason
    assert any("cleanup failed" in error for error in summary.finalization_errors)
    report = (orchestrator.run_dir / "report.md").read_text()
    assert "original failure" in report
    assert "cleanup failed" in report
    assert (orchestrator.run_dir / "cost.json").is_file()


def test_runs_reserve_unique_ids_before_touching_the_workspace(tmp_path, monkeypatch):
    monkeypatch.setattr("team.orchestrator.orchestrator.LLMClient", lambda *args: None)
    config = Config(workspace_dir=tmp_path / "workspaces", runs_dir=tmp_path / "runs", use_docker=False)
    first = Orchestrator(config)
    second = Orchestrator(config)
    assert first.run_id != second.run_id

    other_workspace = tmp_path / "other"
    with pytest.raises(FileExistsError):
        Orchestrator(config, workspace=other_workspace, run_id=first.run_id)
    with pytest.raises(ValueError, match="Invalid run ID"):
        Orchestrator(config, workspace=other_workspace, run_id="../outside")
    assert not other_workspace.exists()
