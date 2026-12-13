from __future__ import annotations

from pathlib import Path

import pytest

SPEC = """plugin = "p"
name = "tool-run"
req = "P-01"
description = "Run the tool on the project and copy its report. Use when asked to run the tool."
summary = "Run the tool and copy its report."
does = "A command runs the tool. The model copies the report."
steps = ["Run the command.", "Copy the report. Do not change a line of it."]
limits = ["The tool reads the project folder only."]

[[commands]]
module = "devkit_demo.tool"
args = ["--count", "2"]
make_target = "tool-run"
help = "Run the tool on the project"

[reference]
file = "rules.md"
title = "The rules of the tool"
text = "The tool counts the files of the project."

[evals]
trigger = "Run the tool on this project."
behaviour = "Run the tool on this project and report the result. Change no file."
expect = "tool: \\\\d+ files"
judge = "The answer gives the line of the tool. It adds no result that the tool did not print."
negative = "What does the word tool mean in English?"
negative_answer = "The answer explains the word. It does not run the tool."
"""
TOOL = """import argparse

ap = argparse.ArgumentParser()
ap.add_argument("--count", type=int, default=0)
print(f"tool: {ap.parse_args().count} files, 0 findings")
"""
MANIFEST = '{"name": "p", "version": "1.0.0", "description": "A plugin."}'
MARKET = '{"plugins": [{"name": "p", "source": "./plugins/p", "version": "1.0.0", "description": "A plugin."}]}'


def write_tree(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


@pytest.fixture
def marketplace(tmp_path: Path) -> Path:
    write_tree(
        tmp_path,
        {
            ".claude-plugin/marketplace.json": MARKET,
            "plugins/p/.claude-plugin/plugin.json": MANIFEST,
            "plugins/p/src/devkit_demo/__init__.py": "",
            "plugins/p/src/devkit_demo/tool.py": TOOL,
            "devkit.toml": "[lints]\nste_level = 1\n",
            "docs/devkit.mk": "DEVKIT_PYTHON ?= uv run python\n",
            "spec.toml": SPEC,
        },
    )
    return tmp_path
