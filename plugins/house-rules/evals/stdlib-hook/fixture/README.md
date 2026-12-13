# Config guard

This repo holds one Claude Code plugin, `config-guard`. `pyproject.toml` lists PyYAML and pydantic.

`plugins/config-guard/scripts/settings.py` reads a settings file with PyYAML and pydantic. A release tool uses it, so its code stays as it is.

`settings.example.yaml` shows the shape of a settings file. The top keys are `name`, `owner` and `checks`. Each item of `checks` has a `name` and a `level`, and the level is `low` or `high`.
