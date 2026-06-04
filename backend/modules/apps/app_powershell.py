from __future__ import annotations

import json
import subprocess
from typing import Any


def run_powershell_json(script: str, timeout: int = 25) -> list[dict[str, Any]]:
    """
    Executa um script PowerShell e tenta ler a saída como JSON.

    No Windows do Helix isso funciona sem dependências extras.
    Em Linux/container, tende a retornar lista vazia.
    """
    try:
        completed = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                script,
            ],
            capture_output=True,
            text=True,
            timeout=timeout,
            encoding="utf-8",
            errors="ignore",
        )
    except Exception:
        return []

    output = (completed.stdout or "").strip()
    if not output:
        return []

    try:
        data = json.loads(output)
    except json.JSONDecodeError:
        return []

    if isinstance(data, dict):
        return [data]

    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]

    return []