from __future__ import annotations

import os
from pathlib import Path

def load_local_env () -> None:
    env_path = Path.cwd() / ".env"

    if not env_path.exists():
        return
    
    for line in env_path.read_text(encoding="utf-8").splitlines():
        
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")

        os.environ[key] = value

load_local_env()


DEFAULT_OBSIDIAN_ROOT_PATH = Path.home() / "Documents" / "Helix Vault"

OBSIDIAN_ROOT_PATH = Path(
    os.getenv("OBSIDIAN_ROOT_PATH", str(DEFAULT_OBSIDIAN_ROOT_PATH))
).expanduser().resolve()

HELIX_BRAIN_DIR = Path(
    os.getenv(
        "OBSIDIAN_BRAIN_PATH",
        str(OBSIDIAN_ROOT_PATH / "Helix Brain 1.0"),
    )
).expanduser().resolve()

HELIX_LOGS_DIR = Path(
    os.getenv(
        "OBSIDIAN_LOGS_PATH",
        str(OBSIDIAN_ROOT_PATH / "Helix Logs"),
    )
).expanduser().resolve()

# Compatibilidade com código antigo que ainda importa esse nome.
OBSIDIAN_VAULT_PATH = HELIX_BRAIN_DIR
OBSIDIAN_VAULT_DIR = HELIX_BRAIN_DIR

BRAIN_FOLDERS = {
    "root": HELIX_BRAIN_DIR,
    "versions": HELIX_BRAIN_DIR / "Versions",
    "projects": HELIX_BRAIN_DIR / "Projects",
    "memory": HELIX_BRAIN_DIR / "Memory",
    "reports": HELIX_BRAIN_DIR / "Reports",
}

LOGS_FOLDERS = {
    "root": HELIX_LOGS_DIR,
    "chat": HELIX_LOGS_DIR / "Chat",
    "events": HELIX_LOGS_DIR / "Events",
    "errors": HELIX_LOGS_DIR / "Errors",
    "system": HELIX_LOGS_DIR / "System",
    "reports": HELIX_LOGS_DIR / "Reports",
}


def ensure_obsidian_structure() -> None:
    OBSIDIAN_ROOT_PATH.mkdir(parents=True, exist_ok=True)
    HELIX_BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    HELIX_LOGS_DIR.mkdir(parents=True, exist_ok=True)

    for folder in BRAIN_FOLDERS.values():
        folder.mkdir(parents=True, exist_ok=True)

    for folder in LOGS_FOLDERS.values():
        folder.mkdir(parents=True, exist_ok=True)