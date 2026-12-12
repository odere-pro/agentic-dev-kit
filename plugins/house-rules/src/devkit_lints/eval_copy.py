from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

MANIFEST = Path(".claude-plugin") / "plugin.json"
USAGE_ERROR = 2


def copy(src: Path, dest: Path) -> Path:
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns("__pycache__", "results"))
    manifest = dest / MANIFEST
    data = json.loads(manifest.read_text(encoding="utf-8"))
    kept = {key: value for key, value in data.items() if key != "dependencies"}
    manifest.write_text(json.dumps(kept, indent=2) + "\n", encoding="utf-8")
    return dest


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="eval_copy", description="Copy a plugin for `claude plugin eval` without its dependencies."
    )
    ap.add_argument("src", type=Path)
    ap.add_argument("dest", type=Path)
    args = ap.parse_args(argv)
    if not (args.src / MANIFEST).is_file():
        print(f"eval_copy: no plugin manifest: {args.src / MANIFEST}", file=sys.stderr)
        return USAGE_ERROR
    print(copy(args.src, args.dest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
