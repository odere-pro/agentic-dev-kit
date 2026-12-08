"""A loader whose own import fails."""

import module_that_is_not_installed_xyz  # noqa: F401


def load(path):
    return {}
