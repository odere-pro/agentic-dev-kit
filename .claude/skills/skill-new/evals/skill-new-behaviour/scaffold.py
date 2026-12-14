''''exec python3 -I "$0" "$@" # '''
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(sys.argv[0]).resolve().parent
src = here.parents[4] / "plugins/house-rules/src"
shutil.copytree(here / "fixture", ".", dirs_exist_ok=True)
skip = shutil.ignore_patterns("__pycache__", "test_*.py", "conftest.py")
shutil.copytree(src, ".devkit-src", ignore=skip)
run = "PYTHONPATH=.devkit-src python3 -m devkit_lints"
make = (
    f"skill-new:\n\t{run}.skill_new --spec $(SPEC) $(ARGS)\n"
    f"skill-standard:\n\t{run}.skill_standard $(if $(SKILL),--skill $(SKILL),)\n"
    f"check:\n\t{run}.skill_lint\n\t{run}.skill_standard\n"
)
Path("Makefile").write_text(make, encoding="utf-8")
subprocess.run(["git", "init", "-q", "."], check=True)
subprocess.run(["git", "add", "."], check=True)
subprocess.run(
    ["git", "-c", "user.name=eval", "-c", "user.email=eval@localhost", "commit", "-q", "-m", "chore: start"],
    check=True,
)
