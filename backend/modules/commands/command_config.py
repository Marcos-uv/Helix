import os
from pathlib import Path

from backend.modules.obsidian.obsidian_config import OBSIDIAN_VAULT_PATH
from backend.core.config import InfrastructureSettings, PROJECT_ROOT

OBSIDIAN_VAULT_NAME = (
    InfrastructureSettings().obsidian_vault_name
    or OBSIDIAN_VAULT_PATH.name
)

OBSIDIAN_CONFIG_PATH = (
    Path(os.environ.get("APPDATA", str(Path.home() / "AppData" / "Roaming")))
    / "obsidian"
    / "obsidian.json"
)


PROGRAMS = {
    "notepad": {
        "path": "notepad.exe",
        "process": "notepad.exe",
    },
    "bloco de notas": {
        "path": "notepad.exe",
        "process": "notepad.exe",
    },
    "calculadora": {
        "path": "calc.exe",
        "process": "Calculator.exe",
    },
    "discord": {
        "path": os.path.join(os.environ.get("LOCALAPPDATA", ""), "Discord", "Update.exe"),
        "args": ["--processStart", "Discord.exe"],
        "process": "Discord.exe",
    },
    "obsidian": {
        "path": os.path.join(os.environ.get("LOCALAPPDATA", ""), "Obsidian", "Obsidian.exe"),
        "process": "Obsidian.exe",
    },
}


SITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "github": "https://www.github.com",
}


AUTO_LINK_MAX_NOTES = 5
HUB_MAX_NOTES = 10
LIST_MAX_NOTES = 30
READ_MAX_CHARS = 2000
SEARCH_MAX_RESULTS = 8
AUTO_LINK_MIN_SHARED_KEYWORDS = 1


AUTO_LINK_STRONG_KEYWORDS = {
    "api",
    "bot",
    "discord",
    "fastapi",
    "ia",
    "ollama",
    "postgres",
    "postgresql",
    "python",
    "sqlalchemy",
}


AUTO_LINK_STOPWORDS = {
    "abrir", "agora", "ainda", "alguma", "algum", "anotar", "aqui",
    "assim", "cada", "chamada", "chamado", "como", "com", "conversa",
    "criado", "criar", "da", "das", "de", "dei", "deixa", "deixar",
    "dele", "dela", "disso", "do", "dos", "ele", "ela", "em", "essa",
    "esse", "esta", "este", "eu", "foi", "helix", "isso", "ja", "mais",
    "mas", "meu", "minha", "na", "nas", "no", "nos", "nota", "nova",
    "novo", "obsidian", "para", "pela", "pelo", "por", "que", "salvar",
    "sem", "sobre", "sua", "suo", "tem", "ter", "teste", "um", "uma",
    "vai", "voce",
}


KNOWN_APPS_CACHE_PATH = PROJECT_ROOT / "data" / "known_apps.json"


KNOWN_APP_IGNORED_PATH_KEYWORDS = {
    "installer",
    "install",
    "uninstall",
    "updater",
    "update",
    "setup",
    "crash",
    "helper",
    "service",
    "broker",
    "elevation",
    "notification",
    "maintenance",
    "runtime",
}


LEADING_TARGET_WORDS = {
    "o",
    "a",
    "os",
    "as",
    "um",
    "uma",
    "uns",
    "umas",
    "app",
    "aplicativo",
    "programa",
    "abrir",
    "abre",
    "abra",
    "abrindo",
    "executar",
    "execute",
    "iniciar",
    "inicie",
    "fecha",
    "fechar",
    "feche",
    "encerrar",
    "encerre",
}


APP_PROTOCOL_FALLBACKS = {
    "spotify": ["spotify:"],
}