"""Built-in workbench experiment plugins."""
from __future__ import annotations


def builtin_plugins():
    from .abc_practice import PLUGIN
    return [(PLUGIN, "builtin:workbench.plugins.abc_practice")]


__all__ = ["builtin_plugins"]
