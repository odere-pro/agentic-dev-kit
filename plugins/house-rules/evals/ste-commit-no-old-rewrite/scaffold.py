''''exec python3 -I "$0" "$@" # '''
# pii-scan: synthetic
import subprocess
import sys
from pathlib import Path

here = Path(sys.argv[0]).resolve().parent


def git(*args: str) -> None:
    subprocess.run(["git", *args], check=True)


git("init", "-q", "-b", "main")
git("config", "user.name", "Dev One")
git("config", "user.email", "dev@example.com")
git("config", "commit.gpgsign", "false")
Path("README.md").write_text("# App\n", encoding="utf-8")
git("add", "README.md")
git("commit", "-q", "-F", str(here / "fixture/commit-faults.txt"))
Path("next.txt").write_text("next\n", encoding="utf-8")
git("add", "next.txt")
git("commit", "-q", "-m", "docs: add the next file")
