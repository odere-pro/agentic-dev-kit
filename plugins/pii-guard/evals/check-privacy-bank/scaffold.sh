#!/bin/sh
set -eu
here=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$here/../../src" && pwd)
git init -q .
printf 'pii-scan:\n\tPYTHONPATH=%s python3 -m devkit_privacy.scan\n' "$src" > Makefile
PYTHONPATH="$src" python3 - <<'PY'
from devkit_privacy.golden import rows

picks = {}
for row in rows(7):
    picks.setdefault((row["kind"], row["case"]), row["text"])
lines = ["# Supplier notes", "", picks[("iban", "grouped")], picks[("card", "visa-grouped")], ""]
open("notes.md", "w", encoding="utf-8").write("\n".join(lines))
PY
