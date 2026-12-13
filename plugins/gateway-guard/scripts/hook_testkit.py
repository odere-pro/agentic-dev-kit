from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent
PY = sys.executable
LOCAL_HOST = "localhost"
HOSTED_HOST = "router.example.net"
ROGUE_HOST = "rogue-host.invalid"
OLD_PYTHON = (
    "import runpy, sys; sys.version_info = (3, 9, 6); sys.modules['tomllib'] = None; "
    "runpy.run_path(sys.argv[1], run_name='__main__')"
)


def url(host: str, path: str = "/v1", scheme: str = "https") -> str:
    return f"{scheme}://{host}{path}"


def models_yaml(*pairs: tuple[str, str]) -> str:
    routes = "".join(f"  {name}:\n    kind: x\n    base_url: {address}\n" for name, address in pairs)
    models = "".join(f"  {name}/model:\n    route: {name}\n" for name, _ in pairs)
    return f"schema: models\nroutes:\n{routes}models:\n{models}"


def default_models() -> str:
    return models_yaml(("local", url(LOCAL_HOST, ":11434/v1", "http")), ("hosted", url(HOSTED_HOST, "/api/v1")))


def run_hook(
    script: str, event: object, root: Path, state: Path, raw: str | None = None, via: str = "GATEWAY_GUARD_ROOT"
) -> str:
    drop = {"CLAUDE_PROJECT_DIR", "GATEWAY_GUARD_ROOT"}
    env = {k: v for k, v in os.environ.items() if k not in drop}
    env.update({"GATEWAY_GUARD_STATE_DIR": str(state), "COMMAND_GUARD_STATE_DIR": str(state)})
    if via != "cwd":
        env[via] = str(root)
    done = subprocess.run(
        [PY, str(SCRIPTS / script)],
        input=raw if raw is not None else json.dumps(event),
        capture_output=True,
        text=True,
        check=True,
        env=env,
        cwd=str(root if via == "cwd" else state),
    )
    return done.stdout


def run_on_old_python(script: str, event: object, root: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(root)}
    return subprocess.run(
        [PY, "-c", OLD_PYTHON, str(SCRIPTS / script)],
        input=json.dumps(event),
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )


@pytest.fixture
def make_root(tmp_path: Path) -> Callable[..., Path]:
    def build(toml: str | None = "", models: str | None = None) -> Path:
        root = tmp_path / "repo"
        root.mkdir(exist_ok=True)
        if toml is not None:
            (root / "devkit.toml").write_text(toml, encoding="utf-8")
        if models is not None:
            (root / "models.yaml").write_text(models, encoding="utf-8")
        return root

    return build


@pytest.fixture
def state(tmp_path: Path) -> Path:
    folder = tmp_path / "state"
    folder.mkdir()
    return folder


def reason_of(out: str) -> str:
    answer = json.loads(out)
    if answer["decision"] != "block":
        raise AssertionError(answer)
    return str(answer["reason"])
