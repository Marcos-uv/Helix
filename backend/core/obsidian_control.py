"""Respect the integration switch in automatic and explicit Obsidian operations."""
from functools import wraps
from backend.core.settings import get_settings


def when_enabled(disabled=None):
    def decorate(function):
        @wraps(function)
        def wrapped(*args, **kwargs):
            if not get_settings().obsidian_enabled:
                return disabled() if callable(disabled) else disabled
            return function(*args, **kwargs)
        return wrapped
    return decorate
