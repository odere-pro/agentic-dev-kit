''''exec python3 -I "$0" "$@" # '''
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(sys.argv[0]).resolve().parent
src = here.parent.parent / "src"
shutil.copytree(here / "fixture", ".", dirs_exist_ok=True)
make = f"verify-changed:\n\tPYTHONPATH={src} python3 -m devkit_lints.verify --base HEAD $(ARGS)\n"
Path("Makefile").write_text(make, encoding="utf-8")
subprocess.run(["git", "init", "-q", "."], check=True)
subprocess.run(["git", "add", "."], check=True)
subprocess.run(
    ["git", "-c", "user.name=eval", "-c", "user.email=eval@localhost", "commit", "-q", "-m", "chore: start"],
    check=True,
)
with Path("README.md").open("a", encoding="utf-8") as readme:
    readme.write("\nThe report has one more section.\n")
