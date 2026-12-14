''''exec python3 -I "$0" "$@" # '''
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(sys.argv[0]).resolve().parent
found = [p / "plugins/house-rules/src" for p in here.parents if (p / "plugins/house-rules/src").is_dir()]
src = found[0] if found else here.parents[2] / "house-rules" / "src"
if not src.is_dir():
    sys.exit(f"scaffold: no source of the plugin house-rules: {src}")
shutil.copytree(here / "fixture", ".", dirs_exist_ok=True)
skip = shutil.ignore_patterns("__pycache__", "test_*.py", "conftest.py")
for pkg in sorted(p.name for p in src.iterdir() if p.is_dir() and p.name.startswith("devkit_")):
    shutil.copytree(src / pkg, pkg, ignore=skip)
subprocess.run(["git", "init", "-q", "."], check=True)
subprocess.run(["git", "add", "."], check=True)
subprocess.run(
    ["git", "-c", "user.name=eval", "-c", "user.email=eval@localhost", "commit", "-q", "-m", "chore: start"],
    check=True,
)
