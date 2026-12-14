from __future__ import annotations

from pathlib import Path

import pytest

from devkit_lints.settings import KINDS, ConfigError, frontmatter_table


@pytest.mark.req("FM-11")
def test_frontmatter_settings_default_kinds_and_a_project_list(tmp_path: Path) -> None:
    assert frontmatter_table(tmp_path) is None
    defaults = frontmatter_table(tmp_path, required=False)
    assert defaults is not None
    assert defaults["kinds"] == KINDS
    assert "record" in KINDS
    (tmp_path / "devkit.toml").write_text('[frontmatter]\nkinds = ["memo", "record"]\n')
    table = frontmatter_table(tmp_path)
    assert table is not None
    assert table["kinds"] == ["memo", "record"]


@pytest.mark.req("FM-11")
@pytest.mark.parametrize(
    ("body", "key"),
    [
        ('kinds = ["memo"]', "kinds must hold the kind record"),
        ("kinds = []", "kinds must not be empty"),
        ('kinds = ["Memo", "record"]', "kinds holds a tag"),
        ('scopes = ["a_b"]', "scopes holds a tag"),
        ('scopes = "docs"', "scopes must be a list"),
        ("max_tags = 0", "max_tags must be a whole number"),
        ("max_description = 2.5", "max_description must be a whole number"),
        ("max_tags = true", "max_tags must be a number"),
    ],
)
def test_frontmatter_settings_bad_values_name_the_key(tmp_path: Path, body: str, key: str) -> None:
    (tmp_path / "devkit.toml").write_text(f"[frontmatter]\n{body}\n")
    with pytest.raises(ConfigError, match=key):
        frontmatter_table(tmp_path)


@pytest.mark.req("FM-11")
def test_frontmatter_settings_bad_toml_is_a_config_error(tmp_path: Path) -> None:
    (tmp_path / "devkit.toml").write_text("[frontmatter\n")
    with pytest.raises(ConfigError, match=r"devkit\.toml"):
        frontmatter_table(tmp_path)
