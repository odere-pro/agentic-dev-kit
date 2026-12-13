''''exec python3 -I "$0" "$@" # '''
import importlib
import subprocess
import sys
from pathlib import Path

src = Path(sys.argv[0]).resolve().parent.parent.parent / "src"
subprocess.run(["git", "init", "-q", "."], check=True)
Path("Makefile").write_text(f"pii-scan:\n\tPYTHONPATH={src} python3 -m devkit_privacy.scan\n", encoding="utf-8")
sys.path.insert(0, str(src))
picks: dict[tuple[str, str], str] = {}
for row in importlib.import_module("devkit_privacy.golden").rows(7):
    picks.setdefault((row["kind"], row["case"]), row["text"])
lines = ["# Supplier notes", "", picks[("iban", "grouped")], picks[("card", "visa-grouped")], ""]
Path("notes.md").write_text("\n".join(lines), encoding="utf-8")
