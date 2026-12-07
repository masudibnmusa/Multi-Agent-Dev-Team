import pytest

from team.sandbox.docker_manager import DockerManager, ExecResult
from team.tools.test_runner import run_tests


@pytest.mark.parametrize(("case", "passed"), [("", False), ("<skipped />", False), ("passing", True)])
def test_existing_green_suite_also_needs_a_passing_task_test(tmp_path, monkeypatch, case, passed):
    sandbox = DockerManager()

    def run(workspace, command):
        report = next(arg.split("=", 1)[1] for arg in command if arg.startswith("--junitxml="))
        new_case = (
            f'<testcase file="tests/test_new.py">{case if case != "passing" else ""}</testcase>'
            if case else ""
        )
        (workspace / report).write_text(
            f'<testsuite><testcase file="tests/test_old.py" />{new_case}</testsuite>'
        )
        return ExecResult(0, "1 passed", "")

    monkeypatch.setattr(sandbox, "run", run)
    result = run_tests(sandbox, tmp_path, required_files=["tests/test_new.py"])
    assert result.passed is passed
