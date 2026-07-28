from __future__ import annotations

import os
import socket
import ssl
import sys
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def load_local_env() -> None:
    env_path = Path.cwd() / ".env"

    if not env_path.exists():
        return

    for raw_line in env_path.read_text(
        encoding="utf-8",
    ).splitlines():
        line = raw_line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)

        key = key.strip()
        value = value.strip().strip('"').strip("'")

        if key:
            os.environ[key] = value


load_local_env()

def speak_helix_response(text: str) -> None:
    if not text:
        return

    try:
        from backend.core.voice_handler import speak_text

        speak_text(text)

    except Exception as exc:
        print(f"[TTS indisponivel] {exc}")


TWITCH_BOT_TOKEN = os.getenv("TWITCH_BOT_TOKEN")
TWITCH_BOT_NICK = os.getenv("TWITCH_BOT_NICK")
TWITCH_CHANNEL = os.getenv("TWITCH_CHANNEL")

HELIX_API_URL = os.getenv(
    "HELIX_API_URL",
    "http://127.0.0.1:8001/chat",
)

HELIX_TWITCH_OBSERVE_URL = os.getenv(
    "HELIX_TWITCH_OBSERVE_URL",
    "http://127.0.0.1:8001/library/twitch/observe",
)


if not TWITCH_BOT_TOKEN:
    raise RuntimeError(
        "TWITCH_BOT_TOKEN não configurado no .env",
    )

if not TWITCH_BOT_NICK:
    raise RuntimeError(
        "TWITCH_BOT_NICK não configurado no .env",
    )

if not TWITCH_CHANNEL:
    raise RuntimeError(
        "TWITCH_CHANNEL não configurado no .env",
    )


TWITCH_BOT_NICK = TWITCH_BOT_NICK.lower()
TWITCH_CHANNEL = TWITCH_CHANNEL.lower().lstrip("#")


# Conversa fixa para o chat público da Twitch.
# Isso evita criar um conversation_id novo a cada mensagem.
TWITCH_CONVERSATION_ID: int | None = None


def send_to_helix(
    user_name: str,
    message: str,
) -> str | None:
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

        returned_conversation_id = data.get(
            "conversation_id",
        )

        if returned_conversation_id is not None:
            TWITCH_CONVERSATION_ID = int(
                returned_conversation_id,
            )

            print(
                "[Conversation ID Twitch] "
                f"{TWITCH_CONVERSATION_ID}"
            )

        else:
            print(
                "[Aviso] Backend não retornou "
                "conversation_id.",
            )

        helix_response = (
            data.get("response")
            or str(data)
        )

        print("[Helix]")
        print(helix_response)

        return helix_response

    except requests.RequestException as exc:
        print(
            f"Erro de conexão ao chamar Helix: {exc}",
        )

        return None

    except (ValueError, TypeError) as exc:
        print(
            "Erro ao interpretar a resposta da Helix: "
            f"{exc}",
        )

        return None


def send_twitch_observation(
    user_name: str,
    message: str,
) -> None:
    """
    Envia para a biblioteca somente mensagens com gatilho explícito.

    Mensagens comuns da Twitch continuam seguindo apenas para o chat
    público da Helix.
    """
    normalized_message = message.strip().lower()

    learning_prefixes = (
        "!aprender ",
        "!registrar ",
        "!learn ",
    )

    if not normalized_message.startswith(
        learning_prefixes,
    ):
        return

    payload = {
        "username": user_name,
        "channel": TWITCH_CHANNEL,
        "message": message,
    }

    try:
        response = requests.post(
            HELIX_TWITCH_OBSERVE_URL,
            json=payload,
            timeout=15,
        )

        if response.status_code != 200:
            print(
                "[Library/Twitch] Falha:",
                response.status_code,
                response.text,
            )

            return

        result = response.json()

        print(
            "[Library/Twitch]",
            result.get(
                "message",
                "Resposta sem mensagem.",
            ),
        )

        candidate_id = result.get(
            "candidate_id",
        )

        if candidate_id is not None:
            print(
                "[Library/Twitch] "
                f"Candidate ID: {candidate_id}"
            )

    except requests.RequestException as exc:
        print(
            "[Library/Twitch] Erro de conexão: "
            f"{exc}",
        )

    except ValueError as exc:
        print(
            "[Library/Twitch] Resposta inválida: "
            f"{exc}",
        )


def parse_privmsg(
    line: str,
) -> tuple[str, str] | None:
    """
    Exemplo de linha da Twitch:

    :usuario!usuario@usuario.tmi.twitch.tv
    PRIVMSG #canal :mensagem aqui
    """
    if " PRIVMSG " not in line:
        return None

    try:
        prefix, message_part = line.split(
            " PRIVMSG ",
            1,
        )

        user_name = (
            prefix
            .split("!", 1)[0]
            .lstrip(":")
        )

        _, message = message_part.split(
            " :",
            1,
        )

        return (
            user_name,
            message.strip(),
        )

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

    twitch_socket.connect(
        (
            "irc.chat.twitch.tv",
            6697,
        )
    )

    twitch_socket.send(
        f"PASS {TWITCH_BOT_TOKEN}\r\n".encode(
            "utf-8",
        )
    )

    twitch_socket.send(
        f"NICK {TWITCH_BOT_NICK}\r\n".encode(
            "utf-8",
        )
    )

    twitch_socket.send(
        f"JOIN #{TWITCH_CHANNEL}\r\n".encode(
            "utf-8",
        )
    )

    print(
        f"Conectado como: {TWITCH_BOT_NICK}",
    )

    print(
        f"Canal monitorado: {TWITCH_CHANNEL}",
    )

    print(
        "Conversation ID Twitch: "
        "será criado na primeira mensagem.",
    )

    print("Aguardando mensagens...")

    buffer = ""

    while True:
        try:
            data = twitch_socket.recv(
                2048,
            ).decode(
                "utf-8",
                errors="ignore",
            )

        except OSError as exc:
            print(
                f"Erro ao receber dados da Twitch: {exc}",
            )
            break

        if not data:
            print(
                "A conexão com a Twitch foi encerrada.",
            )
            break

        buffer += data

        lines = buffer.split("\r\n")
        buffer = lines.pop()

        for line in lines:
            if not line:
                continue

            #print(f"[RAW] {line}")

            if line.startswith("PING"):
                twitch_socket.send(
                    "PONG :tmi.twitch.tv\r\n".encode(
                        "utf-8",
                    )
                )
                continue

            parsed = parse_privmsg(
                line,
            )

            if parsed is None:
                continue

            user_name, user_message = parsed

            # Se futuramente a Helix usar uma conta separada como bot,
            # este bloqueio poderá ser ativado para evitar que ela
            # processe as próprias mensagens.
            #
            # if user_name.lower() == TWITCH_BOT_NICK:
            #     continue

            print(
                "\n"
                + "=" * 80
            )

            print(
                f"[Twitch/{user_name}] "
                f"{user_message}"
            )

            print("-" * 80)

            send_twitch_observation(
                user_name=user_name,
                message=user_message,
            )

            helix_response = send_to_helix(
                user_name=user_name,
                message=user_message,
            )

            if helix_response:
                speak_helix_response(helix_response)

    try:
        twitch_socket.close()

    except OSError:
        pass


if __name__ == "__main__":
    main()