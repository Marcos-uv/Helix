from backend.core.config import get_identity_settings
from backend.core.obsidian_control import when_enabled
from datetime import datetime
from pathlib import Path

from backend.modules.obsidian.obsidian_config import (
    HELIX_LOGS_DIR,
    ensure_obsidian_structure,
)
from backend.modules.obsidian.file_utils import (
    append_to_file,
    write_file_if_missing,
)


@when_enabled(None)
def log_command_to_obsidian(
    user_message: str,
    action: str,
    target: str,
    result: str,
    user_name: str | None = None,
) -> Path:

    if user_name is None:
        user_name = get_identity_settings().helix_user_name

    ensure_obsidian_structure()

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_path = HELIX_LOGS_DIR / "Comandos" / "Log de Comandos.md"

    if not log_path.exists():
        initial_content = """# Log de Comandos

Este arquivo registra comandos executados pelo Helix.

"""
        write_file_if_missing(log_path, initial_content)

    markdown = f"""
---

## Comando — {now}

- **Usuário:** {user_name}
- **Mensagem:** {user_message}
- **Ação:** {action}
- **Alvo:** {target}
- **Resultado:** {result}
"""

    append_to_file(log_path, markdown)

    return log_path


@when_enabled(None)
def log_error_to_obsidian(
    error: str,
    context: str = "backend",
    user_message: str | None = None,
    user_name: str | None = None,
) -> Path:

    if user_name is None:
        user_name = get_identity_settings().helix_user_name

    ensure_obsidian_structure()

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_path = HELIX_LOGS_DIR / "Erros" / "Log de Erros.md"

    if not log_path.exists():
        initial_content = """# Log de Erros

Este arquivo registra erros capturados pelo Helix.

"""
        write_file_if_missing(log_path, initial_content)

    markdown = f"""
---

## Erro — {now}

- **Usuário:** {user_name}
- **Contexto:** {context}
"""

    if user_message:
        markdown += f"- **Mensagem do usuário:** {user_message}\n"

    markdown += f"""
- **Erro:** `{error}`
"""

    append_to_file(log_path, markdown)

    return log_path


@when_enabled(None)
def log_event_to_obsidian(
    event: str,
    context: str = "system",
    details: str | None = None,
    user_name: str | None = None,
) -> Path:

    if user_name is None:
        user_name = get_identity_settings().helix_user_name

    ensure_obsidian_structure()

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_path = HELIX_LOGS_DIR / "Eventos" / "Log de Eventos.md"

    if not log_path.exists():
        initial_content = """# Log de Eventos

Este arquivo registra eventos normais do Helix.

"""
        write_file_if_missing(log_path, initial_content)

    markdown = f"""
---

## Evento — {now}

- **Usuário:** {user_name}
- **Contexto:** {context}
- **Evento:** {event}
"""

    if details:
        markdown += f"- **Detalhes:** {details}\n"

    append_to_file(log_path, markdown)

    return log_path


@when_enabled(None)
def log_conversation_to_obsidian(
    user_message: str,
    ai_response: str,
    user_name: str | None = None,
) -> Path:
    if user_name is None:
        user_name = get_identity_settings().helix_user_name

    ensure_obsidian_structure()

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_path = HELIX_LOGS_DIR / "Conversas" / "Log de Conversas.md"

    if not log_path.exists():
        initial_content = """# Log de Conversas

Este arquivo registra interações importantes ou resumidas do Helix.

"""
        write_file_if_missing(log_path, initial_content)

    short_user_message = user_message.strip()
    short_ai_response = ai_response.strip()

    if len(short_user_message) > 500:
        short_user_message = short_user_message[:500] + "..."

    if len(short_ai_response) > 800:
        short_ai_response = short_ai_response[:800] + "..."

    markdown = f"""
---

## Conversa — {now}

- **Usuário:** {user_name}

### Mensagem
{short_user_message}

### Resposta do Helix
{short_ai_response}
"""

    append_to_file(log_path, markdown)

    return log_path