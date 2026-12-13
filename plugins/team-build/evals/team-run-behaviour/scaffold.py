''''exec python3 -I "$0" "$@" # '''
import shutil
import subprocess
import sys
from pathlib import Path

here = Path(sys.argv[0]).resolve().parent
shutil.copytree(here / "fixture", ".", dirs_exist_ok=True)
Path("devkit_tasks").symlink_to(here.parent.parent / "src/devkit_tasks")
subprocess.run(["git", "init", "-q", "."], check=True)
