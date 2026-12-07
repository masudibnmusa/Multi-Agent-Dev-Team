from types import SimpleNamespace

import pytest

from evaluation import ablation_runner
from evaluation.benchmark_features import FEATURES
from evaluation.metrics import print_table, summarize
from team.config import Config


@pytest.mark.parametrize(("submitted", "internal_tests_pass"), [(True, True), (True, False), (False, True)])
def test_baseline_records_observed_success_and_leaves_team_metrics_unset(
    tmp_path, monkeypatch, capsys, submitted, internal_tests_pass,
):
    terminal_input = {"summary": "done"} if submitted else None
    llm = SimpleNamespace(run_loop=lambda **kwargs: SimpleNamespace(terminal_input=terminal_input))
    monkeypatch.setattr(ablation_runner, "LLMClient", lambda *args: llm)
    monkeypatch.setattr(ablation_runner, "run_tests", lambda *args: SimpleNamespace(passed=internal_tests_pass))
    monkeypatch.setattr(ablation_runner, "run_hidden_tests", lambda *args: True)

    result = ablation_runner.run_one(FEATURES[0], "single_agent", 1, tmp_path, Config(use_docker=False))
    assert result.success
    assert result.internal_success is (submitted and internal_tests_pass)
    assert result.rounds is result.tasks_total is result.tasks_done is None
    metrics = summarize([result])
    assert metrics["single_agent"]["avg_rounds"] is None
    print_table(metrics)
    assert "n/a" in capsys.readouterr().out
