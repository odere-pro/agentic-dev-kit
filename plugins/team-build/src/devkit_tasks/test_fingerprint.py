from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import pytest

from devkit_tasks.fingerprint import Change, Fingerprint, compare, porcelain_paths, report, take

pytestmark = pytest.mark.req("R5-S7")


class FakeGit:
    def __init__(self, head: str, status: str) -> None:
        self.head = head
        self.status = status

    def __call__(self, args: Sequence[str], root: Path) -> str:
        if list(args) == ["rev-parse", "HEAD"]:
            return self.head
        return self.status if args[0] == "status" else ""


def _tree(tmp_path: Path) -> Path:
    (tmp_path / "TASKS.md").write_text("tasks", encoding="utf-8")
    (tmp_path / "a.py").write_text("a", encoding="utf-8")
    (tmp_path / "b.py").write_text("b", encoding="utf-8")
    return tmp_path


def test_porcelain_paths_reads_codes_and_skips_the_origin_of_a_rename() -> None:
    text = " M a.py\0?? new file.py\0R  to.py\0from.py\0"
    assert porcelain_paths(text) == (("M", "a.py"), ("??", "new file.py"), ("R", "to.py"))


def test_take_hashes_the_head_the_dirty_files_and_the_task_file(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    now = take(root, root / "TASKS.md", FakeGit("abc1234\n", " M a.py\0 D gone.py\0"), frozenset())
    assert now.head == "abc1234"
    assert set(now.files) == {"a.py", "gone.py"}
    assert now.files["gone.py"].endswith(":gone")
    assert len(now.tasks) == 64


def test_take_leaves_out_the_ignored_paths(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    git = FakeGit("abc1234", " M a.py\0 M out/tasks-state.json\0")
    now = take(root, root / "TASKS.md", git, (root / "out" / "tasks-state.json",))
    assert set(now.files) == {"a.py"}


def test_take_marks_a_missing_head_as_none(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    assert take(root, root / "TASKS.md", FakeGit("", ""), frozenset()).head == "none"


def test_compare_finds_no_change_for_equal_prints() -> None:
    a = Fingerprint("h1", {"a.py": "M:1"}, "t1")
    assert compare(a, a) == Change(saved=True, head=None, files=(), tasks=False)


def test_compare_names_head_files_and_task_file() -> None:
    old = Fingerprint("h1", {"a.py": "M:1", "b.py": "M:2"}, "t1")
    new = Fingerprint("h2", {"a.py": "M:9", "c.py": "M:3"}, "t2")
    assert compare(old, new) == Change(saved=True, head=("h1", "h2"), files=("a.py", "b.py", "c.py"), tasks=True)


def test_compare_without_a_saved_print_is_a_change() -> None:
    change = compare(None, Fingerprint("h", {}, "t"))
    assert change.saved is False


def test_report_says_no_for_no_change() -> None:
    assert report(Change(saved=True, head=None, files=(), tasks=False)) == ("changed: no",)


def test_report_lists_what_changed_and_caps_the_files_at_20() -> None:
    files = tuple(f"f{i:02d}.py" for i in range(25))
    lines = report(Change(saved=True, head=("1234567890", "abcdefabcd"), files=files, tasks=True))
    assert lines[0] == "changed: yes"
    assert lines[1] == "head: 1234567 -> abcdefa"
    assert lines[2].startswith("files: f00.py, f01.py")
    assert lines[2].endswith("f19.py, and 5 more")
    assert "f20.py" not in lines[2]
    assert lines[3] == "task file: changed"


def test_report_says_when_no_print_was_saved() -> None:
    assert report(Change(saved=False, head=None, files=(), tasks=False)) == ("changed: yes", "state: no saved print")


def test_fingerprint_round_trips_through_json_data() -> None:
    a = Fingerprint("h1", {"a.py": "M:1"}, "t1")
    assert Fingerprint.from_data(a.to_data()) == a


@pytest.mark.parametrize(
    "data", [[], {"head": 1}, {"head": "h", "files": [], "tasks": "t"}, {"head": "h", "files": {"a": 1}, "tasks": "t"}]
)
def test_fingerprint_rejects_bad_data(data: object) -> None:
    with pytest.raises(ValueError, match="fingerprint"):
        Fingerprint.from_data(data)
