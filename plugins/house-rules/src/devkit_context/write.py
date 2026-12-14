from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from devkit_context.block import BlockRules, block_problems, render_block, split_block, utc_text
from devkit_context.finding import FAIL, Finding
from devkit_context.git import GitLog


def stamp(
    path: Path,
    description: str,
    tags: list[str],
    timestamp: str | None,
    now: Callable[[], datetime],
    rules: BlockRules,
) -> list[Finding]:
    text = path.read_text(encoding="utf-8")
    if split_block(text) is not None:
        return [Finding(rules.path, "WR-01", FAIL, "the file has a block, and stamp does not change a block")]
    new = render_block(description, tags, timestamp or utc_text(now())) + "\n" + text.lstrip("\n")
    split = split_block(new)
    problems = block_problems(*split, rules) if split else []
    if problems:
        return problems
    path.write_text(new, encoding="utf-8")
    return []


def restore(path: Path, root: Path, git: GitLog) -> list[Finding]:
    rel = path.resolve().relative_to(root.resolve()).as_posix()
    text = path.read_text(encoding="utf-8")
    if split_block(text) is not None:
        return []
    old = git.show("HEAD", rel)
    split = split_block(old) if old is not None else None
    if split is None:
        return [Finding(rel, "WR-02", FAIL, "the committed file has no block to restore")]
    block = "\n".join(["---", *split[0], "---"]) + "\n"
    path.write_text(block + "\n" + text.lstrip("\n"), encoding="utf-8")
    return []
