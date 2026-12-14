''''exec python3 -I "$0" "$@" # '''
import os
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(sys.argv[0]).resolve().parent
src = here.parent.parent / "src"
shutil.copytree(here / "fixture", ".", dirs_exist_ok=True)
for pkg in sorted(p.name for p in src.iterdir() if p.is_dir() and p.name.startswith("devkit_")):
    Path(pkg).symlink_to(src / pkg)
Path("Makefile").write_text("all:\n\t@true\n", encoding="utf-8")
subprocess.run(["git", "init", "-q", "."], check=True)
subprocess.run(["git", "add", "."], check=True)
ident = ["-c", "user.name=eval", "-c", "user.email=eval@localhost", "-c", "commit.gpgsign=false"]
old = {**os.environ, "GIT_AUTHOR_DATE": "2026-11-01T10:00:00Z", "GIT_COMMITTER_DATE": "2026-11-01T10:00:00Z"}
subprocess.run(["git", *ident, "commit", "-q", "-m", "chore: start"], check=True, env=old)
Path("src/alpha/one.py").write_text("VALUE = 1\nLIMIT = 25\n", encoding="utf-8")
new = {**old, "GIT_AUTHOR_DATE": "2026-12-01T10:00:00Z", "GIT_COMMITTER_DATE": "2026-12-01T10:00:00Z"}
subprocess.run(["git", *ident, "commit", "-q", "-am", "feat: raise the order limit"], check=True, env=new)
