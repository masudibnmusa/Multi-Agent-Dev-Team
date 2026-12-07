from __future__ import annotations

import os
import re
from pathlib import Path

from team.tools.git_tools import visible_files

IGNORE_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
ENV_TEMPLATES = {".env.example", ".env.sample", ".env.template"}
MAX_READ_CHARS = 20000


def _private(path: Path) -> bool:
    return any(
        part in IGNORE_DIRS
        or (part == ".env" or part.startswith(".env.")) and part not in ENV_TEMPLATES
        for part in path.parts
    )


def _resolve(root: Path, rel: str) -> Path:
    root = root.resolve()
    path = root / rel
    target = path.resolve()
    if not target.is_relative_to(root) or not path.is_relative_to(root):
        raise ValueError(f"Path escapes workspace: {rel}")
    if _private(path.relative_to(root)) or _private(target.relative_to(root)):
        raise ValueError(f"Path is private: {rel}")
    return target


def _read_path(root: Path, rel: str) -> Path:
    path = _resolve(root, rel)
    visible = visible_files(root)
    if visible is not None and path.relative_to(root.resolve()).as_posix() not in visible:
        raise ValueError(f"Path is unavailable for reading: {rel}")
    return path


def _iter_files(root: Path, start: Path):
    visible = visible_files(root)
    for dirpath, dirnames, filenames in os.walk(start):
        dirnames[:] = sorted(d for d in dirnames if not _private(Path(d)))
        for name in sorted(filenames):
            path = Path(dirpath) / name
            rel = path.relative_to(root)
            if (
                not _private(rel) and not path.is_symlink() and path.is_file()
                and (visible is None or rel.as_posix() in visible)
            ):
                yield path


def list_files(root: Path, path: str = ".") -> str:
    start = _resolve(root, path)
    if not start.exists():
        return f"ERROR: {path} does not exist"
    root_r = root.resolve()
    files = [p.relative_to(root_r).as_posix() for p in _iter_files(root_r, start)]
    if not files:
        return "(no files)"
    out = "\n".join(files[:300])
    if len(files) > 300:
        out += f"\n... {len(files) - 300} more"
    return out


def read_file(root: Path, path: str, start_line: int | None = None, end_line: int | None = None) -> str:
    p = _read_path(root, path)
    if not p.is_file():
        return f"ERROR: {path} is not a file"
    lines = p.read_text(errors="replace").splitlines()
    s = max((start_line or 1) - 1, 0)
    e = end_line or len(lines)
    out = "\n".join(f"{i + 1:>5}  {line}" for i, line in enumerate(lines[s:e], start=s))
    if len(out) > MAX_READ_CHARS:
        out = out[:MAX_READ_CHARS] + "\n... [truncated; use start_line/end_line]"
    return out or "(empty file)"


def search_code(root: Path, pattern: str, path: str = ".") -> str:
    try:
        rx = re.compile(pattern)
    except re.error as e:
        return f"ERROR: invalid regex: {e}"
    root_r = root.resolve()
    hits: list[str] = []
    start = _resolve(root, path)
    files = [_read_path(root, path)] if start.is_file() else _iter_files(root_r, start)
    for p in files:
        try:
            text = p.read_text()
        except (UnicodeDecodeError, OSError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if rx.search(line):
                hits.append(f"{p.relative_to(root_r).as_posix()}:{n}: {line.strip()}")
                if len(hits) >= 100:
                    return "\n".join(hits) + "\n... (100 match limit)"
    return "\n".join(hits) or "(no matches)"


def write_file(root: Path, path: str, content: str) -> str:
    p = _resolve(root, path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
    return f"Wrote {len(content)} chars to {path}"


def edit_file(root: Path, path: str, old_str: str, new_str: str) -> str:
    p = _read_path(root, path)
    if not p.is_file():
        return f"ERROR: {path} is not a file"
    text = p.read_text()
    count = text.count(old_str)
    if count == 0:
        return "ERROR: old_str not found"
    if count > 1:
        return f"ERROR: old_str appears {count} times; include more context so it is unique"
    p.write_text(text.replace(old_str, new_str, 1))
    return f"Edited {path}"


def write_test_file(root: Path, path: str, content: str) -> str:
    target = _resolve(root, path)  # check the resolved path: "tests/../src/test_x.py" must not pass
    tests_dir = root.resolve() / "tests"
    if tests_dir not in target.parents or not target.name.startswith("test_") or target.suffix != ".py":
        return "ERROR: test files must be written to tests/test_*.py"
    return write_file(root, path, content)
