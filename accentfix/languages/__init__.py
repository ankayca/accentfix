"""Language plugins. Each is a subpackage named after its ISO 639-1 code."""

from __future__ import annotations

import importlib
import pkgutil

from .base import Language

__all__ = ["Language", "available", "get_language"]

_cache: dict = {}


def available() -> list:
    """Codes of the installed language plugins, sorted."""
    return sorted(m.name for m in pkgutil.iter_modules(__path__) if m.ispkg)


def get_language(code: str) -> Language:
    """Load a plugin by code ("tr"). Raises ValueError for an unknown code."""
    code = code.strip().lower()
    if code not in _cache:
        if code not in available():
            raise ValueError(
                f"unknown language {code!r}; available: {', '.join(available())}"
            )
        module = importlib.import_module(f"{__name__}.{code}")
        _cache[code] = module.LANGUAGE
    return _cache[code]
