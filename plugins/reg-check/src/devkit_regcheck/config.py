"""The `[regcheck]` table of `devkit.toml`: where a project keeps the files the rules read.

Paths are relative to the project root. `{app}` becomes the app folder. An empty path means the
project did not name the file, and the rule that needs it fails with a message that names the key.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import devkit_config

DEFAULTS: dict[str, object] = {
    "regulations": "{app}/spec/regulations.yaml",
    "requirements": "{app}/spec/2-requirements.md",
    "readme": "{app}/spec/README.md",
    "profile": "{app}/spec/regulation-profile.yaml",
    "answers": "{app}/docs/reg-review.md",
    "app_src": "{app}/src",
    "eval_dir": "{app}/eval",
    "code_dirs": [],
    "secret_dirs": [],
    "gateway_factory": "",
    "gateway_client": "",
    "tracing": "",
    "audit": "",
    "models": "",
    "models_loader": "",
    "loader_paths": [],
    "ai_inventory": "docs/ai-inventory.md",
    "gateway_call": "gateway.run",
    "allowed_hosts": ["localhost", "127.0.0.1", "example.com", "example.se"],
    "audit_fields": [],
    "audit_call": "AuditWriter",
    "lock_file": "",
    "output_schema": "",
    "hazards": [],
}


@dataclass(frozen=True)
class Config:
    root: Path
    values: dict[str, object]

    @classmethod
    def for_root(cls, root: Path) -> Config:
        values = devkit_config.table(root, "regcheck", DEFAULTS)
        unknown = sorted(set(values) - set(DEFAULTS))
        if unknown:
            raise ValueError(f"devkit.toml [regcheck]: unknown keys {', '.join(unknown)}")
        return cls(root=root, values=values)

    def text(self, key: str) -> str:
        return str(self.values[key])

    def path(self, key: str, app: str = "") -> Path | None:
        raw = self.text(key)
        return self.root / raw.format(app=app) if raw else None

    def paths(self, key: str) -> list[Path]:
        raw = self.values[key]
        return [self.root / str(p) for p in raw] if isinstance(raw, list) else []

    def hosts(self) -> set[str]:
        raw = self.values["allowed_hosts"]
        return {str(h) for h in raw} if isinstance(raw, list) else set()

    def strings(self, key: str) -> list[str]:
        raw = self.values[key]
        return [str(s) for s in raw] if isinstance(raw, list) else []

    def tables(self, key: str) -> list[dict[str, object]]:
        raw = self.values[key]
        return [dict(row) for row in raw if isinstance(row, dict)] if isinstance(raw, list) else []
