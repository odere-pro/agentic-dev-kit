''''exec python3 -I "$0" "$@" # '''
import shutil
import subprocess
import sys
from pathlib import Path

plugin = Path(sys.argv[0]).resolve().parent.parent.parent
shutil.copytree(plugin / "tests/fixtures/demo", ".", dirs_exist_ok=True)
shutil.rmtree("demo_gate/__pycache__", ignore_errors=True)
for pkg in ("devkit_regcheck", "devkit_config", "devkit_privacy"):
    Path(pkg).symlink_to(plugin / "src" / pkg)
subprocess.run(["git", "init", "-q", "."], check=True)
