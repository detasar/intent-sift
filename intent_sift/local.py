"""Trusted process configuration; tool arguments never choose storage or routing."""
import os
import re
from pathlib import Path


def identifier(value):
    if not isinstance(value, str):
        raise ValueError("identifier must be text")
    value = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", value, flags=re.ASCII):
        raise ValueError("use 1-64 ASCII letters, digits, hyphens or underscores")
    return value


def database_path():
    # Only the human launching a process can set this. Resolve once at startup.
    configured = os.environ.get("INTENT_SIFT_DB")
    path = Path(configured).expanduser() if configured else Path.home() / ".intent-sift" / "inbox.sqlite3"
    if not path.is_absolute():
        raise ValueError("INTENT_SIFT_DB must be an absolute local path")
    return path
