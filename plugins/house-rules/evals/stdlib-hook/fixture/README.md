# Config guard

This repo holds one Claude Code plugin, `config-guard`. A hook of the plugin checks each write to a YAML settings file.

The top keys of a settings file are `name`, `owner` and `checks`. Other top keys are not permitted.
