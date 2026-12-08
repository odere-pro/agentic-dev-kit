"""The `[worklog]` table of `devkit.toml`. Paths are relative to the project root; `{app}` is the app folder."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import devkit_config

DEFAULTS: dict[str, object] = {
    "log": "docs/work-log.jsonl",
    "activity": "out/worklog-activity.jsonl",
    "out": "{app}/docs/ai-work-log.md",
    "requirements": "{app}/spec/2-requirements.md",
    "thresholds": "{app}/eval/thresholds.yaml",
    "eval_results": "{app}/eval/RESULTS.md",
    "trace_out": "out/{app}-ac-report.md",
    "acceptance": "{app}/spec/acceptance.yaml",
    "ref_pattern": r"[A-Z]+-[MS]\d+",
    "must_marker": "-M",
    "blocks": ["PREP", "SETUP", "FRAME", "DATA", "CORE", "EVAL", "PAGE", "ARCH", "PART5", "SLIDES", "LOG"],
    "extra_apps": ["shared"],
    "budget_min": 180,
    "idle_gap_min": 20,
    "sessions_dir": "",
}


@dataclass(frozen=True)
class Config:
    root: Path
    values: dict[str, object]
    apps: tuple[str, ...]

    @classmethod
    def for_root(cls, root: Path) -> Config:
        values = devkit_config.table(root, "worklog", DEFAULTS)
        unknown = sorted(set(values) - set(DEFAULTS))
        if unknown:
            raise ValueError(f"devkit.toml [worklog]: unknown keys {', '.join(unknown)}")
        return cls(root=root, values=values, apps=tuple(devkit_config.apps(root)))

    def path(self, key: str, app: str = "") -> Path:
        return self.root / str(self.values[key]).format(app=app)

    def number(self, key: str) -> int:
        return int(str(self.values[key]))

    def words(self, key: str) -> tuple[str, ...]:
        raw = self.values[key]
        return tuple(str(w) for w in raw) if isinstance(raw, list) else ()

    @property
    def ref_core(self) -> str:
        return str(self.values["ref_pattern"]).strip("^$")

    def is_ref(self, ref: str) -> bool:
        return bool(re.fullmatch(self.ref_core, ref)) or ref in self.words("blocks")

    @property
    def row_apps(self) -> tuple[str, ...]:
        return (*self.apps, *self.words("extra_apps"))
