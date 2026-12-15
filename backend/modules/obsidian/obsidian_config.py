from __future__ import annotations
from backend.core.obsidian_control import when_enabled
from pathlib import Path
from backend.core.config import InfrastructureSettings


# -------------------------------------------------------------------
# Caminhos principais
# -------------------------------------------------------------------

_config = InfrastructureSettings()

DEFAULT_OBSIDIAN_ROOT_PATH = (
    Path.home()
    / "Documents"
    / "Helix Vault"
)

OBSIDIAN_ROOT_PATH = (
    _config.obsidian_root_path
    or DEFAULT_OBSIDIAN_ROOT_PATH
).resolve()

HELIX_BRAIN_DIR = (
    _config.obsidian_brain_path
    or OBSIDIAN_ROOT_PATH / "Helix Brain 1.0"
).resolve()

HELIX_LOGS_DIR = (
    _config.obsidian_logs_path
    or OBSIDIAN_ROOT_PATH / "Helix Logs"
).resolve()

OBSIDIAN_VAULT_PATH = HELIX_BRAIN_DIR
OBSIDIAN_VAULT_DIR = HELIX_BRAIN_DIR

# -------------------------------------------------------------------
# Biblioteca da Helix
# -------------------------------------------------------------------

HELIX_LIBRARY_DIR = HELIX_BRAIN_DIR / "Library"

HELIX_LIBRARY_INBOX_DIR = (
    HELIX_LIBRARY_DIR
    / "Inbox"
)

HELIX_LIBRARY_PROCESSED_DIR = (
    HELIX_LIBRARY_INBOX_DIR
    / "Processed"
)

HELIX_LIBRARY_PUBLISHED_DIR = (
    HELIX_LIBRARY_DIR
    / "Published"
)


LIBRARY_CATEGORY_FOLDERS = {
    "language": HELIX_LIBRARY_PUBLISHED_DIR / "Language",
    "culture": HELIX_LIBRARY_PUBLISHED_DIR / "Culture",
    "technology": HELIX_LIBRARY_PUBLISHED_DIR / "Technology",
    "social": HELIX_LIBRARY_PUBLISHED_DIR / "Social",
    "research": HELIX_LIBRARY_PUBLISHED_DIR / "Research",
    "helix": HELIX_LIBRARY_PUBLISHED_DIR / "Helix",
    "general": HELIX_LIBRARY_PUBLISHED_DIR / "General",
}


# -------------------------------------------------------------------
# Estrutura do Brain
# -------------------------------------------------------------------

BRAIN_FOLDERS = {
    "root": HELIX_BRAIN_DIR,
    "versions": HELIX_BRAIN_DIR / "Versions",
    "projects": HELIX_BRAIN_DIR / "Projects",
    "memory": HELIX_BRAIN_DIR / "Memory",
    "reports": HELIX_BRAIN_DIR / "Reports",

    "library": HELIX_LIBRARY_DIR,
    "library_inbox": HELIX_LIBRARY_INBOX_DIR,
    "library_published": HELIX_LIBRARY_PUBLISHED_DIR,
    "library_processed": HELIX_LIBRARY_PROCESSED_DIR,

    **{
        f"library_{category}": folder
        for category, folder in LIBRARY_CATEGORY_FOLDERS.items()
    },
}


# -------------------------------------------------------------------
# Estrutura dos logs
# -------------------------------------------------------------------

LOGS_FOLDERS = {
    "root": HELIX_LOGS_DIR,
    "chat": HELIX_LOGS_DIR / "Chat",
    "events": HELIX_LOGS_DIR / "Events",
    "errors": HELIX_LOGS_DIR / "Errors",
    "system": HELIX_LOGS_DIR / "System",
    "reports": HELIX_LOGS_DIR / "Reports",
}


# -------------------------------------------------------------------
# Inicialização
# -------------------------------------------------------------------

@when_enabled(None)
def ensure_obsidian_structure() -> None:
    """
    Garante que a estrutura oficial do Obsidian exista.

    A função apenas cria pastas ausentes. Ela não move, sobrescreve
    ou apaga notas existentes.
    """
    OBSIDIAN_ROOT_PATH.mkdir(
        parents=True,
        exist_ok=True,
    )

    for folder in BRAIN_FOLDERS.values():
        folder.mkdir(
            parents=True,
            exist_ok=True,
        )

    for folder in LOGS_FOLDERS.values():
        folder.mkdir(
            parents=True,
            exist_ok=True,
        )

