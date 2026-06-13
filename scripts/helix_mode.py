# scripts/helix_mode.py

import sys
import urllib.request
import urllib.error
import json


BASE_URL = "http://127.0.0.1:8001"


COMMANDS = {
    "status": ("GET", "/admin/runtime"),
    "public-on": ("POST", "/admin/public-mode/on"),
    "public-off": ("POST", "/admin/public-mode/off"),
    "mute": ("POST", "/admin/mute"),
    "unmute": ("POST", "/admin/unmute"),
}


def request(method: str, path: str) -> dict:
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
        print(f"Erro: não consegui conectar em {url}")
        print(f"Detalhe: {error}")
        sys.exit(1)


def main() -> None:
    if len(sys.argv) < 2:
        print("Uso:")
        print("  python scripts/helix_mode.py status")
        print("  python scripts/helix_mode.py public-on")
        print("  python scripts/helix_mode.py public-off")
        print("  python scripts/helix_mode.py mute")
        print("  python scripts/helix_mode.py unmute")
        sys.exit(1)

    command = sys.argv[1].strip().lower()

    if command not in COMMANDS:
        print(f"Comando inválido: {command}")
        print("Comandos disponíveis:")
        for name in COMMANDS:
            print(f"  - {name}")
        sys.exit(1)

    method, path = COMMANDS[command]
    data = request(method, path)

    print("Helix Runtime")
    print(f"  ok: {data.get('ok')}")
    print(f"  access_profile: {data.get('access_profile')}")
    print(f"  muted: {data.get('muted')}")

    if data.get("message"):
        print(f"  message: {data.get('message')}")


if __name__ == "__main__":
    main()