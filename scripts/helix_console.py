from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request


BASE_URL = "http://127.0.0.1:8001"

COMMANDS = {
    "status": ("GET", "/admin/runtime"),
    "public-on": ("POST", "/admin/public-mode/on"),
    "public-off": ("POST", "/admin/public-mode/off"),
    "mute": ("POST", "/admin/mute"),
    "unmute": ("POST", "/admin/unmute"),
}


ALIASES = {
    "status": [
        "status",
        "estado",
        "ver status",
        "mostra status",
        "como ta",
        "como tá",
        "como esta",
        "como está",
    ],
    "public-on": [
        "public-on",
        "public on",
        "ativa modo publico",
        "ativa modo público",
        "ativar modo publico",
        "ativar modo público",
        "liga modo publico",
        "liga modo público",
        "modo publico on",
        "modo público on",
    ],
    "public-off": [
        "public-off",
        "public off",
        "desativa modo publico",
        "desativa modo público",
        "desativar modo publico",
        "desativar modo público",
        "desliga modo publico",
        "desliga modo público",
        "modo publico off",
        "modo público off",
        "modo privado",
        "volta pro privado",
    ],
    "mute": [
        "mute",
        "muta",
        "muta helix",
        "muta a helix",
        "silencia",
        "silencia helix",
        "cala a helix",
    ],
    "unmute": [
        "unmute",
        "desmuta",
        "desmuta helix",
        "desmuta a helix",
        "tira do mute",
        "volta a falar",
        "libera a fala",
    ],
}


def normalize_text(text: str) -> str:
    return (text or "").strip().lower()


def parse_command(text: str) -> str | None:
    normalized = normalize_text(text)

    for command, aliases in ALIASES.items():
        if normalized in aliases:
            return command

    return None


def request_backend(method: str, path: str) -> dict:
    url = BASE_URL + path

    req = urllib.request.Request(
        url,
        method=method,
        headers={"Content-Type": "application/json"},
    )

    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw)

    except urllib.error.URLError as error:
        return {
            "ok": False,
            "error": f"Não consegui conectar em {url}",
            "detail": str(error),
        }


def print_state(data: dict) -> None:
    if data.get("error"):
        print(f"[ERRO] {data.get('error')}")
        print(f"Detalhe: {data.get('detail')}")
        return

    print()
    print("Helix Runtime")
    print(f"  access_profile: {data.get('access_profile')}")
    print(f"  muted: {data.get('muted')}")

    if data.get("message"):
        print(f"  message: {data.get('message')}")

    print()


def execute_command(command: str) -> None:
    method, path = COMMANDS[command]
    data = request_backend(method, path)
    print_state(data)


def print_help() -> None:
    print()
    print("Helix Console — bastidor local")
    print()
    print("Comandos:")
    print("  status")
    print("  ativa modo público")
    print("  desativa modo público")
    print("  muta a helix")
    print("  desmuta a helix")
    print("  sair")
    print()


def main() -> None:
    print_help()

    while True:
        try:
            user_input = input("helix> ").strip()
        except KeyboardInterrupt:
            print("\nSaindo.")
            break

        if not user_input:
            continue

        if normalize_text(user_input) in {"sair", "exit", "quit", "q"}:
            print("Console encerrado.")
            break

        if normalize_text(user_input) in {"ajuda", "help", "?"}:
            print_help()
            continue

        command = parse_command(user_input)

        if command is None:
            print()
            print("Comando não reconhecido.")
            print("Isso aqui é console de bastidor, não chat normal da Helix.")
            print("Digite 'ajuda' para ver os comandos.")
            print()
            continue

        execute_command(command)


if __name__ == "__main__":
    main()