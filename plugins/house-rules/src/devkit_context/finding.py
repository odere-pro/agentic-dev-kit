from __future__ import annotations

from dataclasses import dataclass

FAIL = "FAIL"
WARN = "WARN"
NOTE = "note"


@dataclass(frozen=True)
class Finding:
    path: str
    code: str
    status: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}: {self.code} {self.message}"

    def as_dict(self) -> dict[str, str]:
        return {"path": self.path, "code": self.code, "status": self.status, "message": self.message}
