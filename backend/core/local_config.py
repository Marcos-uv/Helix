"""Non-secret local identity; personal values belong in the ignored .env."""
import os
from pathlib import Path

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"


def local_value(key: str, default: str) -> str:
    if os.environ.get(key, "").strip():
        return os.environ[key].strip()
    path = ENV_PATH
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not line.lstrip().startswith("#") and "=" in line:
                name, value = line.split("=", 1)
                if name.strip() == key:
                    return value.strip().strip('"').strip("'") or default
    return default


DEFAULT_USER_NAME = local_value("HELIX_USER_NAME", "usuario")
