from __future__ import annotations

import argparse
import re
import unicodedata
from pathlib import Path

import devkit_config
from devkit_regcheck.config import Config
from devkit_regcheck.core import MIN_ANSWER, Rule
from devkit_regcheck.drift import check_cite, line_hash
from devkit_regcheck.rules import REGISTRY

CITE = re.compile(r"^([\w./-]+\.\w+):(\d+)$")
HEADER = "| Rule | Answer | Sign-off |\n|---|---|---|\n"


class AnswerError(ValueError):
    pass


def _rule(rule_id: str) -> Rule:
    for rules in REGISTRY.values():
        for rule in rules:
            if rule.id == rule_id:
                return rule
    raise AnswerError(f"unknown rule {rule_id}")


def _check_rule(rule_id: str) -> None:
    rule = _rule(rule_id)
    if rule.check is not None and rule.blocks:
        raise AnswerError(f"rule {rule_id} is a code check that fails the build; it takes no answer")


def _check_one_line(name: str, value: str) -> None:
    if value.splitlines() not in ([], [value]):
        raise AnswerError(f"{name} must not hold a line break; it would break the row")
    bad = next((c for c in value if unicodedata.category(c) == "Cc"), None)
    if bad is not None:
        raise AnswerError(f"{name} must not hold the control character U+{ord(bad):04X}")


def _check_text(text: str) -> None:
    if len(text) < MIN_ANSWER:
        raise AnswerError(f"answer has {len(text)} characters; {MIN_ANSWER} or more are needed")
    _check_one_line("answer", text)
    if "|" in text:
        raise AnswerError("answer must not hold a |; it would break the row")


def _pinned(root: Path, cite: str) -> str:
    _check_one_line("cite", cite)
    match = CITE.match(cite)
    if match is None:
        raise AnswerError(f"cite {cite} must be file:line")
    path, number = match.group(1), int(match.group(2))
    if not (root / path).resolve().is_relative_to(root):
        raise AnswerError(f"cite {cite} is outside the project root")
    if problem := check_cite(root, path, number, ""):
        raise AnswerError(f"cite {cite}: {problem}")
    line = (root / path).read_text(encoding="utf-8", errors="replace").splitlines()[number - 1]
    return f"{path}:{number}#{line_hash(line)}"


def _rows(existing: str, rule_id: str, row: str) -> str:
    lines = existing.splitlines() if existing else HEADER.splitlines()
    marker = re.compile(rf"^\|\s*{re.escape(rule_id)}\s*\|")
    if any(marker.match(ln) for ln in lines):
        lines = [row if marker.match(ln) else ln for ln in lines]
    else:
        lines.append(row)
    return "\n".join(lines) + "\n"


def write_answer(cfg: Config, app: str, rule_id: str, cite: str, text: str) -> tuple[Path, str]:
    target = cfg.path("answers", app)
    if target is None:
        raise AnswerError("[regcheck] answers is empty; set the path of the answers file")
    _check_rule(rule_id)
    _check_text(text)
    pinned = _pinned(cfg.root, cite)
    old = target.read_text(encoding="utf-8") if target.is_file() else ""
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(_rows(old, rule_id, f"| {rule_id} | {text} {pinned} | |"), encoding="utf-8")
    return target, pinned


def answer_main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(
        prog="devkit_regcheck answer",
        description="Write one review answer with a pinned file:line into the answers file. A person signs it.",
    )
    ap.add_argument("--app", required=True)
    ap.add_argument("--rule", required=True)
    ap.add_argument("--cite", required=True, help="file:line that proves the answer")
    ap.add_argument("--text", required=True)
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = (args.root or devkit_config.project_root()).resolve()
    known = devkit_config.apps(root)
    if args.app not in known:
        print(f"answer: unknown app {args.app}; [project] apps in devkit.toml lists: {', '.join(known) or 'none'}")
        return 2
    cfg = Config.for_root(root)
    try:
        target, pinned = write_answer(cfg, args.app, args.rule, args.cite, args.text)
    except AnswerError as err:
        print(f"answer: {err}")
        return 2
    print(f"answered {args.rule} {pinned} in {target.relative_to(root)}")
    return 0
