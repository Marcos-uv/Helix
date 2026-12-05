"""Validate Twitch credentials without printing or persisting access tokens."""
from urllib.parse import urlsplit, urlunsplit
import time
import socket
import ssl
import requests


def probe_irc(token: str, nick: str, channel: str) -> None:
    """Authenticate and join only; never sends chat messages or invokes Helix."""
    try:
        context = ssl.create_default_context()
        with socket.create_connection(("irc.chat.twitch.tv", 6697), timeout=10) as raw:
            with context.wrap_socket(raw, server_hostname="irc.chat.twitch.tv") as connection:
                connection.settimeout(15)
                connection.sendall((f"PASS oauth:{token.removeprefix('oauth:')}\r\n"
                                    f"NICK {nick}\r\nJOIN #{channel}\r\n").encode())
                deadline = time.monotonic() + 15
                buffer = ""
                while time.monotonic() < deadline:
                    data = connection.recv(4096)
                    if not data:
                        break
                    buffer += data.decode("utf-8", errors="replace")
                    while "\r\n" in buffer:
                        line, buffer = buffer.split("\r\n", 1)
                        if line.startswith("PING"):
                            connection.sendall(("PONG" + line[4:] + "\r\n").encode())
                        if "Login authentication failed" in line or "Improperly formatted auth" in line:
                            raise RuntimeError("A Twitch recusou a autenticação IRC.")
                        if f" 366 {nick} #{channel} " in line:
                            return
        raise RuntimeError("A Twitch não confirmou a entrada no canal no prazo esperado.")
    except OSError:
        raise RuntimeError("Falha de conexão ao testar o chat IRC da Twitch.") from None


def validate_twitch(token: str, nick: str, channel: str) -> dict:
    token = token.removeprefix("oauth:").strip()
    if not token or not nick or not channel:
        raise RuntimeError("Preencha TWITCH_BOT_TOKEN, TWITCH_BOT_NICK e TWITCH_CHANNEL no .env.")
    try:
        response = requests.get("https://id.twitch.tv/oauth2/validate",
                                headers={"Authorization": f"OAuth {token}"}, timeout=15)
        if response.status_code == 401:
            raise RuntimeError("Token da Twitch inválido ou expirado. Gere uma nova autorização.")
        if response.status_code != 200:
            raise RuntimeError(f"Falha na validação da Twitch (HTTP {response.status_code}).")
        data = response.json()
        if data.get("login", "").lower() != nick.lower():
            raise RuntimeError("TWITCH_BOT_NICK não corresponde à conta autorizada pelo token.")
        if "chat:read" not in data.get("scopes", []):
            raise RuntimeError("O token não possui chat:read, necessário para ler o chat via IRC.")
        channel_response = requests.get("https://api.twitch.tv/helix/users",
            params={"login": channel.lower().lstrip("#")},
            headers={"Authorization": f"Bearer {token}", "Client-Id": data["client_id"]}, timeout=15)
        if channel_response.status_code != 200:
            raise RuntimeError(f"Falha ao conferir o canal (HTTP {channel_response.status_code}).")
        if not channel_response.json().get("data"):
            raise RuntimeError("TWITCH_CHANNEL não corresponde a um canal existente.")
        return {"login": data["login"], "expires_in": data.get("expires_in"),
                "scopes": data.get("scopes", []), "channel": channel.lower().lstrip("#")}
    except requests.RequestException:
        raise RuntimeError("Não foi possível conectar à Twitch para validar a configuração.") from None
    except (ValueError, KeyError):
        raise RuntimeError("A Twitch retornou uma resposta de validação inesperada.") from None


def wait_for_backend(api_url: str, timeout: float = 45) -> bool:
    parts = urlsplit(api_url)
    status_url = urlunsplit((parts.scheme, parts.netloc, "/status", "", ""))
    deadline = time.monotonic() + timeout
    while True:
        try:
            response = requests.get(status_url, timeout=2)
            if response.status_code == 200 and response.json().get("status") == "ok":
                return True
        except (requests.RequestException, ValueError):
            pass
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.5)
