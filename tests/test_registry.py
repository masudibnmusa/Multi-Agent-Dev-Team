from team.tools.registry import ToolContext, ToolRegistry


def test_coder_cannot_write_tests(tmp_path):
    reg = ToolRegistry(ToolContext(tmp_path, sandbox=None))
    for path in ("tests/test_t1.py", "src/../tests/test_t1.py"):
        assert reg.execute("coder", "write_file", {"path": path, "content": "x"}).startswith("ERROR")
    assert not (tmp_path / "tests").exists()
    assert reg.execute("coder", "write_file", {"path": "app.py", "content": "x"}).startswith("Wrote")


def test_tester_records_only_new_task_test_files(tmp_path):
    registry = ToolRegistry(ToolContext(tmp_path, sandbox=None))
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_old.py").write_text("old")
    args = {"path": "tests/test_old.py", "content": "replacement"}
    assert registry.execute("tester_write", "write_test_file", args).startswith("ERROR")
    assert not registry.new_test_files

    args["path"] = "tests/test_new.py"
    assert registry.execute("tester_write", "write_test_file", args).startswith("Wrote")
    assert registry.new_test_files == {"tests/test_new.py"}
