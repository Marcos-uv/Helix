from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any


HELIX_PROJECT_ROOT = Path(
    os.environ.get("HELIX_PROJECT_ROOT", str(Path(__file__).resolve().parents[3]))
).resolve()


KNOWN_PROJECTS: dict[str, dict[str, Any]] = {
    "helix": {
        "name": "Helix",
        "path": str(HELIX_PROJECT_ROOT),
        "description": (
            "Projeto principal da assistente Helix. "
            "Esta pasta representa o próprio sistema/código da Helix."
        ),
        "is_self": True,
        "aliases": [
            "helix",
            "a helix",
            "projeto helix",
            "seu projeto",
            "sua pasta",
            "seu código",
            "seu codigo",
            "você",
            "voce",
            "seu corpo",
            "seu sistema",
        ],
    }
}


IGNORED_DIRS = {
    ".git",
    ".idea",
    ".vscode",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
    "dist",
    "build",
    ".next",
    ".nuxt",
    "coverage",
    "htmlcov",
    "target",
    "bin",
    "obj",
    "logs",
    "log",
    "tmp",
    "temp",
    "cache",
    ".cache",
}


IGNORED_FILE_NAMES = {
    ".env",
    ".env.local",
    ".env.production",
    ".env.development",
    "secrets.json",
    "secret.json",
    "credentials.json",
    "token.json",
    "known_apps.json",
}


TEXT_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".html",
    ".css",
    ".scss",
    ".json",
    ".md",
    ".txt",
    ".yml",
    ".yaml",
    ".toml",
    ".ini",
    ".cfg",
    ".env.example",
    ".bat",
    ".ps1",
    ".sh",
    ".sql",
    ".xml",
    ".gitignore",
    ".dockerfile",
}


IMPORTANT_FILE_NAMES = {
    "main.py",
    "app.py",
    "server.py",
    "manage.py",
    "requirements.txt",
    "pyproject.toml",
    "package.json",
    "vite.config.js",
    "vite.config.ts",
    "next.config.js",
    "README.md",
    "readme.md",
    ".gitignore",
    "docker-compose.yml",
    "Dockerfile",
}


MAX_FILE_READ_CHARS = 20_000
MAX_STRUCTURE_ITEMS = 350
MAX_RECENT_FILES = 30
MAX_PROJECT_SEARCH_RESULTS = 50
MAX_LINE_MATCHES_PER_FILE = 5
MAX_SEARCH_FILE_BYTES = 1_000_000


@dataclass
class ProjectResolution:
    name: str
    path: Path
    description: str = ""
    is_self: bool = False
    source: str = "unknown"

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "path": str(self.path),
            "description": self.description,
            "is_self": self.is_self,
            "source": self.source,
            "exists": self.path.exists(),
        }