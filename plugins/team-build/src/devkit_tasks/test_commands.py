from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest

from devkit_tasks import commands
from devkit_tasks.commands import Context
from devkit_tasks.runners import Ran
from devkit_tasks.state import load
from devkit_tasks.tasks import TaskError

pytestmark = pytest.mark.req("R5-S7")

TASKS = """# Tasks

| id | title | files | acceptance commands | status |
|---|---|---|---|---|
| T1 | First | `a.py` | `make one`; `make two` | done |
| T2 | Second | `b.py` | `make three`; `make four` | open |
| T3 | Third | `c.py` | `make five` | open |
"""


class Fakes:
    def __init__(self) -> None:
        self.head = "aaaaaaa"
        self.status = ""
        self.codes: dict[str, int] = {}
        self.outputs: dict[str, str] = {}
        self.ran: list[str] = []

    def git(self, args: Sequence[str], root: Path) -> str:
        if list(args) == ["rev-parse", "HEAD"]:
            return self.head
        return self.status if args[0] == "status" else ""

    def shell(self, command: str, root: Path, timeout: float) -> Ran:
        self.ran.append(command)
        return Ran(self.codes.get(command, 0), self.outputs.get(command, ""))


@pytest.fixture
def fakes() -> Fakes:
    return Fakes()


@pytest.fixture
def ctx(tmp_path: Path, fakes: Fakes) -> Context:
    (tmp_path / "TASKS.md").write_text(TASKS, encoding="utf-8")
    return Context(
        root=tmp_path,
        tasks=tmp_path / "TASKS.md",
        state=tmp_path / "out" / "tasks-state.json",
        git=fakes.git,
        shell=fakes.shell,
    )


def test_next_prints_id_title_and_commands_of_the_first_open_task(ctx: Context) -> None:
    result = commands.next_task(ctx)
    assert result.code == 0
    assert result.lines == ("id: T2", "title: Second", "command: make three", "command: make four")


def test_next_skips_a_blocked_id(ctx: Context) -> None:
    ctx.blocked.write_text("- T2: blocked after 2 fix rounds. Exit codes: 1.\n", encoding="utf-8")
    assert commands.next_task(ctx).lines[0] == "id: T3"


def test_next_with_no_open_task_exits_3(ctx: Context) -> None:
    ctx.blocked.write_text("- T2: x\n- T3: y\n", encoding="utf-8")
    result = commands.next_task(ctx)
    assert (result.code, result.lines) == (3, ("no task is open",))


def test_next_with_a_missing_task_file_names_the_path(ctx: Context) -> None:
    ctx.tasks.unlink()
    with pytest.raises(TaskError, match=r"TASKS\.md"):
        commands.next_task(ctx)


def test_check_runs_each_command_and_reports_pass(ctx: Context, fakes: Fakes) -> None:
    result = commands.check(ctx, "T2")
    assert result.code == 0
    assert result.lines == ("0 make three", "0 make four", "PASS")
    assert fakes.ran == ["make three", "make four"]


def test_check_failure_counts_a_round(ctx: Context, fakes: Fakes) -> None:
    fakes.codes["make four"] = 2
    first = commands.check(ctx, "T2")
    second = commands.check(ctx, "T2")
    assert first.code == 1
    assert first.lines == ("0 make three", "2 make four", "FAIL", "round 1 of 2")
    assert second.lines[-1] == "round 2 of 2, block the task"
    assert load(ctx.state).rounds == {"T2": 2}


def test_the_round_line_never_goes_over_the_limit(ctx: Context, fakes: Fakes) -> None:
    fakes.codes["make four"] = 2
    lines = [commands.check(ctx, "T2").lines[-1] for _ in range(3)]
    assert lines == ["round 1 of 2", "round 2 of 2, block the task", "round 2 of 2, block the task"]


def test_a_pass_resets_the_rounds_so_block_needs_two_new_failures(ctx: Context, fakes: Fakes) -> None:
    fakes.codes["make four"] = 2
    commands.check(ctx, "T2")
    fakes.codes["make four"] = 0
    commands.check(ctx, "T2")
    fakes.codes["make four"] = 2
    assert commands.check(ctx, "T2").lines[-1] == "round 1 of 2"
    assert commands.block(ctx, "T2", "why").code == 1


def test_a_failed_command_shows_the_last_5_lines_of_its_output(ctx: Context, fakes: Fakes) -> None:
    fakes.codes["make four"] = 2
    fakes.outputs["make three"] = "fine\n"
    fakes.outputs["make four"] = "".join(f"line {i}\n" for i in range(1, 8)) + "\n"
    lines = commands.check(ctx, "T2").lines
    tail = tuple(f"    line {i}" for i in range(3, 8))
    assert lines == ("0 make three", "2 make four", *tail, "FAIL", "round 1 of 2")


def test_check_passes_the_timeout_to_the_shell(tmp_path: Path) -> None:
    (tmp_path / "TASKS.md").write_text(TASKS, encoding="utf-8")
    seen: list[float] = []

    def shell(command: str, root: Path, timeout: float) -> Ran:
        seen.append(timeout)
        return Ran(0)

    ctx = Context(tmp_path, tmp_path / "TASKS.md", tmp_path / "s.json", Fakes().git, shell, timeout=7.0)
    commands.check(ctx, "T3")
    assert seen == [7.0]


def test_check_of_an_unknown_id_is_bad_input(ctx: Context) -> None:
    with pytest.raises(TaskError, match="T9"):
        commands.check(ctx, "T9")


def test_check_of_a_task_without_commands_is_bad_input(ctx: Context) -> None:
    ctx.tasks.write_text(TASKS.replace("`make five`", "none"), encoding="utf-8")
    with pytest.raises(TaskError, match="T3 has no acceptance commands"):
        commands.check(ctx, "T3")


def test_done_refuses_without_a_check(ctx: Context) -> None:
    result = commands.done(ctx, "T2")
    assert result.code == 1
    assert "check T2" in result.lines[0]
    assert "| open |" in ctx.tasks.read_text(encoding="utf-8")


def test_done_refuses_after_a_failed_check(ctx: Context, fakes: Fakes) -> None:
    fakes.codes["make three"] = 1
    commands.check(ctx, "T2")
    assert commands.done(ctx, "T2").code == 1


def test_done_marks_the_row_after_a_passed_check(ctx: Context) -> None:
    commands.check(ctx, "T2")
    result = commands.done(ctx, "T2")
    assert (result.code, result.lines) == (0, ("done: T2",))
    lines = ctx.tasks.read_text(encoding="utf-8").splitlines()
    assert lines[5].endswith("| done |")
    assert lines[6].endswith("| open |")


def test_done_refuses_when_the_row_changed_after_the_check(ctx: Context) -> None:
    commands.check(ctx, "T2")
    ctx.tasks.write_text(TASKS.replace("`make four`", "`make nine`"), encoding="utf-8")
    assert commands.done(ctx, "T2").code == 1


def test_done_on_a_done_task_changes_nothing(ctx: Context) -> None:
    result = commands.done(ctx, "T1")
    assert result.code == 0
    assert ctx.tasks.read_text(encoding="utf-8") == TASKS


def test_block_refuses_before_two_failed_rounds(ctx: Context, fakes: Fakes) -> None:
    fakes.codes["make three"] = 1
    commands.check(ctx, "T2")
    result = commands.block(ctx, "T2", "reason")
    assert result.code == 1
    assert not ctx.blocked.exists()


def test_block_writes_the_entry_after_two_failed_rounds(ctx: Context, fakes: Fakes) -> None:
    fakes.codes["make three"] = 1
    commands.check(ctx, "T2")
    commands.check(ctx, "T2")
    result = commands.block(ctx, "T2", "needs a design change")
    assert (result.code, result.lines) == (0, ("blocked: T2",))
    assert ctx.blocked.read_text(encoding="utf-8") == (
        "- T2: blocked after 2 fix rounds. Exit codes: 1, 0. Reason: needs a design change\n"
    )
    assert commands.next_task(ctx).lines[0] == "id: T3"


def test_block_twice_refuses_the_second_time(ctx: Context, fakes: Fakes) -> None:
    fakes.codes["make three"] = 1
    commands.check(ctx, "T2")
    commands.check(ctx, "T2")
    commands.block(ctx, "T2", "why")
    assert commands.block(ctx, "T2", "why").code == 1


def test_block_with_an_empty_reason_is_bad_input(ctx: Context) -> None:
    with pytest.raises(TaskError, match="reason"):
        commands.block(ctx, "T2", "  ")


def test_changed_without_a_saved_print_says_so_and_save_stores_it(ctx: Context) -> None:
    assert commands.changed(ctx, save=True).lines[:2] == ("changed: yes", "state: no saved print")
    assert commands.changed(ctx, save=False).lines == ("changed: no",)


def test_changed_names_a_new_head_and_a_dirty_file(ctx: Context, fakes: Fakes) -> None:
    commands.changed(ctx, save=True)
    fakes.head = "bbbbbbb"
    fakes.status = " M a.py\0"
    (ctx.root / "a.py").write_text("x", encoding="utf-8")
    assert commands.changed(ctx, save=False).lines == ("changed: yes", "head: aaaaaaa -> bbbbbbb", "files: a.py")


def test_changed_does_not_count_its_own_state_file_or_blocked_file(ctx: Context, fakes: Fakes) -> None:
    commands.changed(ctx, save=True)
    fakes.status = "?? out/tasks-state.json\0?? BLOCKED.md\0"
    assert commands.changed(ctx, save=False).lines == ("changed: no",)


def test_done_keeps_the_saved_print_of_the_task_file_current(ctx: Context) -> None:
    commands.changed(ctx, save=True)
    commands.check(ctx, "T2")
    commands.done(ctx, "T2")
    assert commands.changed(ctx, save=False).lines == ("changed: no",)


def test_done_accepts_the_own_edits_of_the_task_as_the_new_print(ctx: Context, fakes: Fakes) -> None:
    commands.changed(ctx, save=True)
    fakes.status = " M b.py\0"
    (ctx.root / "b.py").write_text("built", encoding="utf-8")
    commands.check(ctx, "T2")
    commands.done(ctx, "T2")
    assert commands.changed(ctx, save=False).lines == ("changed: no",)
    (ctx.root / "b.py").write_text("edited by someone else", encoding="utf-8")
    assert commands.changed(ctx, save=False).lines == ("changed: yes", "files: b.py")


def test_a_task_edit_after_the_saved_print_shows_as_a_task_file_change(ctx: Context) -> None:
    commands.changed(ctx, save=True)
    ctx.tasks.write_text(TASKS + "\nmore\n", encoding="utf-8")
    assert commands.changed(ctx, save=False).lines == ("changed: yes", "task file: changed")
