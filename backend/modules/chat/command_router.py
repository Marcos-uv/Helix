from __future__ import annotations

import re

from backend.core.local_command_parser import parse_local_command
from backend.core.router_service import route_message


def is_confirmation_message(message: str) -> bool:
    text = message.lower().strip()

    confirmations = {
        "confirmar",
        "confirmo",
        "confirme",
        "confirmado",
        "confimar",
        "sim confirmar",
        "sim, confirmar",
        "pode confirmar",
        "pode executar",
        "executar",
    }

    return text in confirmations


def force_command_route(message: str) -> bool:
    text = message.lower().strip()

    command_starts = [
        "abra ",
        "abrir ",
        "abre ",
        "execute ",
        "executar ",
        "feche ",
        "fechar ",
        "encerre ",
        "encerrar ",
        "apague ",
        "apagar ",
        "delete ",
        "deletar ",
        "remova ",
        "remover ",
        "exclua ",
        "excluir ",
        "renomeie ",
        "renomear ",
        "mova ",
        "mover ",
        "crie uma nota",
        "criar nota",
        "adicione em",
        "adicionar em",
        "salve no obsidian",
        "resuma no obsidian",
        "crie no obsidian",
        "busque no obsidian",
        "pesquise no obsidian",
        "procure no obsidian",
    ]

    return any(text.startswith(command) for command in command_starts)


def fallback_command_interpreter(message: str) -> dict | None:
    text = message.lower().strip()

    delete_note_starts = [
        "apague a nota ",
        "apagar a nota ",
        "delete a nota ",
        "deletar a nota ",
        "remova a nota ",
        "remover a nota ",
        "exclua a nota ",
        "excluir a nota ",
    ]

    for start in delete_note_starts:
        if text.startswith(start):
            target = message[len(start):].strip()

            if target:
                return {
                    "action": "obsidian_delete",
                    "target": target,
                }

    rename_note_patterns = [
        r"^renomeie a nota (.+?) para (.+)$",
        r"^renomear a nota (.+?) para (.+)$",
        r"^renomeie nota (.+?) para (.+)$",
        r"^renomear nota (.+?) para (.+)$",
    ]

    for pattern in rename_note_patterns:
        match = re.match(pattern, text)

        if match:
            old_name = match.group(1).strip()
            new_name = match.group(2).strip()

            if old_name and new_name:
                return {
                    "action": "obsidian_rename",
                    "target": f"{old_name}|{new_name}",
                }

    close_starts = [
        "feche ",
        "fechar ",
        "encerre ",
        "encerrar ",
    ]

    for start in close_starts:
        if text.startswith(start):
            target = message[len(start):].strip()

            if target:
                return {
                    "action": "close",
                    "target": target,
                }

    return None


def decide_message_route(user_message: str) -> dict:
    local_command = parse_local_command(user_message)

    if local_command:
        return {
            "type": "command",
            "confidence": 1.0,
            "reason": "Comando reconhecido pelo parser local.",
            "local_command": local_command,
        }

    route = route_message(user_message)

    if force_command_route(user_message):
        return {
            "type": "command",
            "confidence": 1.0,
            "reason": "Forçado como comando por palavra inicial explícita.",
            "local_command": None,
        }

    route["local_command"] = None

    return route