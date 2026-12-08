"""IEC 62304 rules: identified, fixed and versioned software items (paraphrase; confirm with QA/RA)."""

from __future__ import annotations

from pathlib import Path

from devkit_regcheck import chains
from devkit_regcheck import checks as c
from devkit_regcheck.core import Ctx, Finding, Rule


def _lock_file_exists(ctx: Ctx) -> list[Finding]:
    raw = ctx.cfg.text("lock_file")
    if not raw:
        return [c.key_unset("IEC62304-02", "lock_file")]
    path: Path = ctx.root / raw
    return [] if path.is_file() else [Finding("IEC62304-02", "FAIL", f"lock file {raw} does not exist", raw)]


RULES = [
    Rule(
        "IEC62304-01",
        "Each model of each chain has a fixed id tag",
        "IEC 62304 5.3.3, 8.1.2",
        chains.over_members("IEC62304-01", chains.fixed_id),
        why="IEC 62304 8.1.2: each software item of unknown provenance needs a fixed, named version",
        fix="Set the model id to a dated or numbered tag, never latest",
    ),
    Rule(
        "IEC62304-02",
        "A lock file pins the dependencies",
        "IEC 62304 8.1.2",
        _lock_file_exists,
        why="IEC 62304 8.1.2: the configuration of each library must be identifiable and repeatable",
        fix="Commit the lock file and set lock_file in the regcheck table",
    ),
    Rule(
        "IEC62304-03",
        "Prompt files carry @vN",
        "IEC 62304 8.1.1",
        c.prompts_versioned("IEC62304-03"),
        why="IEC 62304 8.1.1: a prompt is a configuration item and needs a version in its name",
        fix="Rename the prompt file to name@vN.md",
    ),
    Rule(
        "IEC62304-04",
        "Safety class is declared",
        "IEC 62304 4.3",
        question="Which software safety class is set for this app, and who set it? Cite the file.",
        severity="medium",
    ),
    Rule(
        "IEC62304-05",
        "Anomalies in model output are tracked",
        "IEC 62304 9",
        question="Where does a wrong or unsafe output get logged and followed up? Cite the process or the tracker.",
        severity="low",
    ),
]
