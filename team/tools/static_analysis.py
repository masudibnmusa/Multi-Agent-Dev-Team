from __future__ import annotations

import ast
import shutil
import subprocess
import sysconfig
from pathlib import Path

from team.sandbox.docker_manager import local_env
from team.tools.file_tools import _iter_files


def _syntax_check(workspace: Path) -> str:
    errors = []
    for path in _iter_files(workspace, workspace):
        if path.suffix != ".py":
            continue
        try:
            ast.parse(path.read_text(errors="replace"))
        except SyntaxError as e:
            errors.append(f"{path.relative_to(workspace).as_posix()}:{e.lineno}: SyntaxError: {e.msg}")
    return "\n".join(errors) or "No syntax errors (install ruff for lint checks)."


def run_static_analysis(workspace: Path) -> str:
    ruff = shutil.which("ruff", path=sysconfig.get_path("scripts"))
    if not ruff:
        return _syntax_check(workspace)
    try:
        proc = subprocess.run(
            [ruff, "check", "--no-cache", "--output-format", "concise", str(workspace.resolve())],
            env=local_env(workspace), capture_output=True, text=True, timeout=60, check=False,
        )
    except (subprocess.TimeoutExpired, OSError) as e:
        return f"Static analysis failed to run: {e}\n" + _syntax_check(workspace)
    out = (proc.stdout + proc.stderr).strip()
    return out or "ruff: no issues found."
