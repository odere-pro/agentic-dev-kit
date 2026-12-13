''''exec python3 -I "$0" "$@" # '''
import shutil
import sys
from pathlib import Path

here = Path(sys.argv[0]).resolve().parent
shutil.copytree(here / "fixture", ".", dirs_exist_ok=True)
for pkg in ("devkit_lints", "devkit_config"):
    Path(pkg).symlink_to(here.parent.parent / "src" / pkg)
