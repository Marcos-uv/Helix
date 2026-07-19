from __future__ import annotations

import os
import socket
import ssl
from pathlib import Path

import requests


def load_local_env() -> None:
    env_path = Path.cwd() / ".env"

    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        os.environ[key.strip()] = value.strip().strip('"').strip("'")


load_local_env()


TWITCH_BOT_TOKEN = os.getenv("TWITCH_BOT_TOKEN")
TWITCH_BOT_NICK = os.getenv("TWITCH_BOT_NICK")
TWITCH_CHANNEL = os.getenv("TWITCH_CHANNEL")
HELIX_API_URL = os.getenv("HELIX_API_URL", "http://127.0.0.1:8001/chat")


if not TWITCH_BOT_TOKEN:
    raise RuntimeError("TWITCH_BOT_TOKEN não configurado no .env")

if not TWITCH_BOT_NICK:
    raise RuntimeError("TWITCH_BOT_NICK não configurado no .env")

if not TWITCH_CHANNEL:
    raise RuntimeError("TWITCH_CHANNEL não configurado no .env")


TWITCH_BOT_NICK = TWITCH_BOT_NICK.lower()
TWITCH_CHANNEL = TWITCH_CHANNEL.lower().lstrip("#")

# Conversa fixa para o chat público da Twitch.
# Isso evita criar um conversation_id novo a cada mensagem.
TWITCH_CONVERSATION_ID: int | None = None


def send_to_helix(user_name: str, message: str) -> str | None:
    global TWITCH_CONVERSATION_ID

    payload = {
        "message": message,
        "user_name": user_name,
        "context_mode": "public_chat",
        "source": "public_simulator",
        "provider": "auto",
        "model": "gpt-5-mini",
    }

    if TWITCH_CONVERSATION_ID is not None:
        payload["conversation_id"] = TWITCH_CONVERSATION_ID

    try:
        response = requests.post(
            HELIX_API_URL,
            json=payload,
            timeout=60,
        )

        if response.status_code != 200:
            print("Erro ao chamar Helix:")
            print("STATUS:", response.status_code)
            print(response.text)
            return None

        data = response.json()

        returned_conversation_id = data.get("conversation_id")

        if returned_conversation_id is not None:
            TWITCH_CONVERSATION_ID = int(returned_conversation_id)
            print(f"[Conversation ID Twitch] {TWITCH_CONVERSATION_ID}")
        else:
            print("[Aviso] Backend não retornou conversation_id.")

        helix_response = data.get("response") or str(data)

        print("[Helix]")
        print(helix_response)

        return helix_response

    except Exception as exc:
        print(f"Erro ao chamar Helix: {exc}")
        return None


def parse_privmsg(line: str) -> tuple[str, str] | None:
    """
    Exemplo de linha da Twitch:
    :usuario!usuario@usuario.tmi.twitch.tv PRIVMSG #canal :mensagem aqui
    """

    if " PRIVMSG " not in line:
        return None

    try:
        prefix, message_part = line.split(" PRIVMSG ", 1)
        user_name = prefix.split("!", 1)[0].lstrip(":")

        _, message = message_part.split(" :", 1)

        return user_name, message.strip()

    except ValueError:
        return None


def main() -> None:
    print("🔌 Conectando no chat da Twitch...")

    raw_socket = socket.socket()
    context = ssl.create_default_context()
    twitch_socket = context.wrap_socket(
        raw_socket,
        server_hostname="irc.chat.twitch.tv",
    )

    twitch_socket.connect(("irc.chat.twitch.tv", 6697))

    twitch_socket.send(f"PASS {TWITCH_BOT_TOKEN}\r\n".encode("utf-8"))
    twitch_socket.send(f"NICK {TWITCH_BOT_NICK}\r\n".encode("utf-8"))
    twitch_socket.send(f"JOIN #{TWITCH_CHANNEL}\r\n".encode("utf-8"))

    print(f"Conectado como: {TWITCH_BOT_NICK}")
    print(f"Canal monitorado: {TWITCH_CHANNEL}")
    print(f"Conversation ID Twitch: será criado na primeira mensagem.")
    print("Aguardando mensagens...")

    buffer = ""

    while True:
        data = twitch_socket.recv(2048).decode("utf-8", errors="ignore")
        buffer += data

        lines = buffer.split("\r\n")
        buffer = lines.pop()

        for line in lines:
            if not line:
                continue

            print(f"[RAW] {line}")

            if line.startswith("PING"):
                twitch_socket.send("PONG :tmi.twitch.tv\r\n".encode("utf-8"))
                continue

            parsed = parse_privmsg(line)

            if not parsed:
                continue

            user_name, user_message = parsed

            # Se você estiver usando a própria conta como bot,
            # deixar isso ativo faria o listener ignorar suas mensagens manuais.
            # Por isso fica comentado por enquanto.
            #
            # Quando criar uma conta separada para a Helix, pode ativar.
            #
            # if user_name.lower() == TWITCH_BOT_NICK:
            #     continue

            print("\n" + "=" * 80)
            print(f"[Twitch/{user_name}] {user_message}")
            print("-" * 80)

            helix_response = send_to_helix(
                user_name=user_name,
                message=user_message,
            )

            # Por enquanto a Twitch é só entrada pública.
            # A saída fica no terminal.
            # Futuro: voz, overlay, avatar ou envio controlado ao chat.
            if helix_response:
                print("[Saída pública temporária]")
                print(helix_response)


if __name__ == "__main__":
    main()