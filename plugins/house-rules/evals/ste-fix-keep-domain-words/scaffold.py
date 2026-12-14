''''exec python3 -I "$0" "$@" # '''
import shutil
import sys
from pathlib import Path

shutil.copytree(Path(sys.argv[0]).resolve().parent / "fixture", ".", dirs_exist_ok=True)
