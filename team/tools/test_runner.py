from __future__ import annotations

import re
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from team.sandbox.docker_manager import DockerManager


@dataclass
class TestRun:
    __test__ = False  # stop pytest from trying to collect this class

    passed: bool
    summary: str
    output_tail: str
    returncode: int


def _summary_line(output: str) -> str:
    for line in reversed(output.splitlines()):
        if re.search(r"\d+ (passed|failed|error)|no tests ran", line):
            return line.strip(" =")
    return ""


def _missing_test_files(report: Path, required_files: list[str]) -> list[str]:
    try:
        cases = ElementTree.parse(report).iter("testcase")
        passed_files = {
            case.attrib["file"] for case in cases
            if "file" in case.attrib and not any(child.tag in {"failure", "error", "skipped"} for child in case)
        }
    except (OSError, ElementTree.ParseError):
        passed_files = set()
    return sorted(set(required_files) - passed_files)


def run_tests(
    sandbox: DockerManager, workspace: Path, target: str = "tests", *, required_files: list[str] | None = None,
) -> TestRun:
    python = "python" if sandbox.use_docker else sys.executable
    command = [python, "-m", "pytest", "-q", "--tb=short", "-p", "no:cacheprovider", target]
    missing: list[str] = []
    if required_files:
        workspace = workspace.resolve()
        with tempfile.TemporaryDirectory(dir=workspace, prefix=".team-tests-") as temp:
            report = Path(temp) / "results.xml"
            result = sandbox.run(workspace, [
                *command, "-o", "junit_family=xunit1", f"--junitxml={report.relative_to(workspace).as_posix()}",
            ])
            if result.returncode == 0:
                missing = _missing_test_files(report, required_files)
    else:
        result = sandbox.run(workspace, command)
    output = (result.stdout + "\n" + result.stderr).strip()
    summary = _summary_line(output)
    if not summary:
        summary = "timed out" if result.timed_out else f"exit code {result.returncode}"
    if missing:
        return TestRun(False, f"No passing tests recorded from {', '.join(missing)}", output[-4000:], 1)
    return TestRun(
        passed=result.returncode == 0,
        summary=summary,
        output_tail=output[-4000:],
        returncode=result.returncode,
    )
