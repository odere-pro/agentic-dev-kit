''''exec python3 -I "$0" "$@" # '''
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
subprocess.run(
    ["git", "-c", "user.name=eval", "-c", "user.email=eval@localhost", "commit", "-q", "-m", "chore: start"],
    check=True,
)
