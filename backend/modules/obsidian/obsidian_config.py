from pathlib import Path


OBSIDIAN_VAULT_PATH = Path(r"C:\Users\usuario\OneDrive\Documentos\Helix Vault")

HELIX_BRAIN_DIR = OBSIDIAN_VAULT_PATH / "Helix Brain"
HELIX_LOGS_DIR = OBSIDIAN_VAULT_PATH / "Helix Logs"

BRAIN_FOLDERS = [
    "Memorias",
    "Decisoes",
    "Regras",
    "Ideias",
    "Arquitetura",
    "Usuarios",
]

LOGS_FOLDERS = [
    "Conversas",
    "Comandos",
    "Erros",
    "Eventos",
]


def ensure_obsidian_structure() -> None:
    HELIX_BRAIN_DIR.mkdir(parents=True, exist_ok=True)
    HELIX_LOGS_DIR.mkdir(parents=True, exist_ok=True)

    for folder in BRAIN_FOLDERS:
        (HELIX_BRAIN_DIR / folder).mkdir(parents=True, exist_ok=True)

    for folder in LOGS_FOLDERS:
        (HELIX_LOGS_DIR / folder).mkdir(parents=True, exist_ok=True)