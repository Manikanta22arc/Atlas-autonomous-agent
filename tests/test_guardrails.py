import pytest
from app.agent.memory import SessionMemory
from app.guardrails.safety import is_risky_action
from app.tools.filesystem_tools import (
    list_workspace_files,
    read_workspace_file,
    write_workspace_file,
)


def test_workspace_sandbox_blocks_traversal():
    with pytest.raises(PermissionError):
        write_workspace_file("../outside_escape.txt", "blocked")


def test_workspace_write_and_read():
    msg = write_workspace_file("_test_note.md", "# Atlas Test\nVerified.")
    assert "Saved _test_note.md" in msg
    assert "Verified." in read_workspace_file("_test_note.md")
    assert "_test_note.md" in list_workspace_files()


def test_guardrail_risk_classification():
    assert is_risky_action("click Submit Application") is True
    assert is_risky_action("click Confirm Payment") is True
    assert is_risky_action("click Next Page") is False


def test_session_memory_window():
    mem = SessionMemory(max_turns=2)
    mem.add_turn("cmd 1", "rep 1")
    mem.add_turn("cmd 2", "rep 2")
    mem.add_turn("cmd 3", "rep 3")
    ctx = mem.format_context()
    assert "cmd 1" not in ctx
    assert "cmd 2" in ctx and "cmd 3" in ctx
