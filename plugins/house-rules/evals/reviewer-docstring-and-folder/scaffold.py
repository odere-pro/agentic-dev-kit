''''exec python3 -I "$0" "$@" # '''
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(sys.argv[0]).resolve().parent


def git(*args: str) -> None:
    subprocess.run(["git", *args], check=True)


shutil.copytree(here / "fixture/base", ".", dirs_exist_ok=True)
git("init", "-q", "-b", "main")
git("config", "user.name", "eval")
git("config", "user.email", "eval")
git("config", "commit.gpgsign", "false")
git("add", "-A")
git("commit", "-q", "-m", "feat: add pricing")
shutil.copytree(here / "fixture/change", ".", dirs_exist_ok=True)
