from __future__ import annotations

import re

from sqlalchemy.orm import Session

from backend.modules.chat.chat_history import save_history
from backend.modules.chat.chat_response import build_chat_response
from backend.services.app_registry_service import (
    cleanup_known_apps,
    find_known_app,
    list_launchable_apps,
    refresh_known_apps_cache,
)
from backend.services.app_scanner_service import scan_apps


def normalize_intent_text(text: str) -> str:
    text = (text or "").lower().strip()

    replacements = {
        "voce": "você",
        "inuteis": "inúteis",
        "aplicativos": "apps",
        "aplicativo": "app",
        "executaveis": "executáveis",
        "caminho": "caminhos",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    text = re.sub(r"\s+", " ", text).strip()
    return text


def interpret_app_registry_intent(message: str) -> dict | None:
    text = normalize_intent_text(message)

    cleanup_words = [
        "limpa",
        "limpar",
        "remove",
        "remover",
        "apaga do registro",
        "apagar do registro",
        "desativa",
        "desativar",
        "exclui do registro",
        "excluir do registro",
    ]

    junk_words = [
        "inúteis",
        "lixo",
        "tranqueira",
        "tranqueiras",
        "installer",
        "updater",
        "helper",
        "setup",
        "registro",
        "apps ruins",
        "programas ruins",
        "caminhos ruins",
    ]

    cache_phrases = [
        "atualiza cache",
        "atualizar cache",
        "atualize cache",
        "recria cache",
        "recriar cache",
        "regenera cache",
        "regenerar cache",
        "gera cache",
        "gerar cache",
        "known apps",
        "known_apps",
        "arquivo known_apps",
    ]

    list_phrases = [
        "quais programas",
        "quais apps",
        "programas você conhece",
        "apps você conhece",
        "o que você sabe abrir",
        "o que consegue abrir",
        "lista os programas",
        "listar programas",
        "mostra os programas",
        "mostrar programas",
        "seu mapa de apps",
        "mapa de programas",
        "mapa de apps",
        "registro de apps",
        "registro dos apps",
        "apps conhecidos",
        "programas conhecidos",
    ]

    scan_words = [
        "escaneia",
        "escaneie",
        "varre",
        "varrer",
        "scan",
        "faz scan",
        "mapear",
        "mapeia",
        "recalcula",
        "recalcular",
        "procura instalados",
        "procurar instalados",
        "detecta",
        "detectar",
    ]

    app_words = [
        "programas",
        "programa",
        "apps",
        "app",
        "instalados",
        "caminhos",
        "atalhos",
        "executáveis",
        "registro de apps",
        "mapa de apps",
        "mapa de programas",
    ]

    find_patterns = [
        r"você conhece (?:o app|o programa|a aplicação|a aplicacao)?\s*(.+)",
        r"procura (?:o app|o programa|a aplicação|a aplicacao)?\s*(.+)",
        r"procurar (?:o app|o programa|a aplicação|a aplicacao)?\s*(.+)",
        r"encontra (?:o app|o programa|a aplicação|a aplicacao)?\s*(.+)",
        r"encontrar (?:o app|o programa|a aplicação|a aplicacao)?\s*(.+)",
        r"acha (?:o app|o programa|a aplicação|a aplicacao)?\s*(.+)",
        r"achar (?:o app|o programa|a aplicação|a aplicacao)?\s*(.+)",
        r"tem (?:o app|o programa)?\s*(.+)\s+no registro",
        r"onde está (?:o app|o programa)?\s*(.+)",
        r"onde esta (?:o app|o programa)?\s*(.+)",
    ]

    # Ordem importa. Limpeza/cache precisam vir antes de listagem,
    # porque frases como "limpa as tranqueiras do registro de apps"
    # também contêm "registro de apps".
    if any(word in text for word in cleanup_words) and any(word in text for word in junk_words):
        return {
            "intent": "cleanup_known_apps",
            "confidence": 0.95,
        }

    if any(phrase in text for phrase in cache_phrases):
        return {
            "intent": "refresh_known_apps_cache",
            "confidence": 0.95,
        }

    has_scan_word = any(word in text for word in scan_words) or (
        ("atualiza" in text or "atualizar" in text or "atualize" in text)
        and "cache" not in text
    )
    has_app_word = any(word in text for word in app_words)

    if has_scan_word and has_app_word:
        return {
            "intent": "scan_apps",
            "confidence": 0.85,
        }

    if any(phrase in text for phrase in list_phrases):
        return {
            "intent": "list_known_apps",
            "confidence": 0.9,
        }

    for pattern in find_patterns:
        match = re.search(pattern, text)

        if match:
            app_name = match.group(1).strip()
            app_name = re.sub(r"[?.!]+$", "", app_name).strip()

            ignored_targets = {
                "",
                "programas",
                "programa",
                "apps",
                "app",
                "aplicativos",
                "registro",
                "mapa",
                "cache",
            }

            if app_name and app_name not in ignored_targets:
                return {
                    "intent": "find_known_app",
                    "confidence": 0.8,
                    "app_name": app_name,
                }

    return None


def build_known_apps_response(db: Session, limit: int = 40) -> str:
    apps = list_launchable_apps(db, limit=limit)

    if not apps:
        return (
            "Ainda não tenho nenhum programa principal salvo no meu registro.\n\n"
            "Mande algo como: `faz uma varredura nos programas instalados`."
        )

    lines = []

    for app in apps[:limit]:
        name = app.get("name", "App desconhecido")
        app_type = app.get("app_type", "unknown")
        process_name = app.get("process_name") or "processo não identificado"

        lines.append(f"- {name} — `{app_type}` — `{process_name}`")

    return (
        f"Conheço {len(apps)} programa(s) principais que parecem úteis para abrir pelo Helix.\n\n"
        + "\n".join(lines)
    )


def build_find_known_app_response(db: Session, app_name: str) -> str:
    app = find_known_app(db, app_name)

    if not app:
        return (
            f"Não encontrei nenhum app salvo com o nome `{app_name}`.\n\n"
            "Você pode mandar `escaneia meus programas` para eu atualizar meu mapa."
        )

    aliases = ", ".join(app.get("aliases") or [])
    aliases_text = aliases if aliases else "sem aliases registrados"

    return (
        "Encontrei este app no registro:\n\n"
        f"- Nome: **{app.get('name')}**\n"
        f"- Tipo: `{app.get('app_type')}`\n"
        f"- Processo: `{app.get('process_name')}`\n"
        f"- Caminho: `{app.get('exe_path')}`\n"
        f"- Aliases: {aliases_text}\n"
        f"- Confiança: `{app.get('confidence')}`"
    )


def handle_app_registry_intent(
    app_registry_intent: dict,
    user_message: str,
    db: Session,
    user_id: int,
    request=None,
    conversation_id: int | None = None,
) -> dict | None:
    intent = app_registry_intent.get("intent")

    if intent == "scan_apps":
        result_data = scan_apps(db, max_depth=5, limit=500)

        result = (
            "Varredura de programas concluída.\n\n"
            f"- Arquivos escaneados: `{result_data.get('scanned_files')}`\n"
            f"- Apps salvos/atualizados: `{result_data.get('saved_apps')}`\n"
            f"- Erros: `{len(result_data.get('errors', []))}`\n\n"
            "Atualizei meu registro de caminhos. O mapa da bagunça instalada foi recalculado."
        )

        save_history(db, user_id, user_message, result, conversation_id)
        return build_chat_response(result, request, conversation_id)

    if intent == "cleanup_known_apps":
        result_data = cleanup_known_apps(db)

        result = (
            "Limpeza do registro de apps concluída.\n\n"
            f"- Entradas desativadas: `{result_data.get('deactivated_count')}`\n\n"
            "Removi do meu mapa itens com cara de installer, updater, helper e outras tranqueiras auxiliares."
        )

        save_history(db, user_id, user_message, result, conversation_id)
        return build_chat_response(result, request, conversation_id)

    if intent == "refresh_known_apps_cache":
        result_data = refresh_known_apps_cache(db)

        result = (
            "Cache dos programas conhecidos atualizado.\n\n"
            f"- Apps ativos no cache: `{result_data.get('count')}`\n\n"
            "O `known_apps.json` foi regenerado com base no PostgreSQL."
        )

        save_history(db, user_id, user_message, result, conversation_id)
        return build_chat_response(result, request, conversation_id)

    if intent == "find_known_app":
        app_name = app_registry_intent.get("app_name")
        result = build_find_known_app_response(db, app_name)

        save_history(db, user_id, user_message, result, conversation_id)
        return build_chat_response(result, request, conversation_id)

    if intent == "list_known_apps":
        result = build_known_apps_response(db, limit=40)

        save_history(db, user_id, user_message, result, conversation_id)
        return build_chat_response(result, request, conversation_id)

    return None