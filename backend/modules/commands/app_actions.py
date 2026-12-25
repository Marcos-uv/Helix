import os
import subprocess
from pathlib import Path
import shutil

from sqlalchemy.orm import Session

from backend.core.database import create_session
from backend.services.app_resolver_service import resolve_app_target
from backend.modules.commands.app_cache import (
    find_known_app_in_cache,
    normalize_app_lookup,
)
from backend.modules.commands.command_config import (
    APP_PROTOCOL_FALLBACKS,
    PROGRAMS,
)
from backend.modules.commands.command_utils import open_via_cmd_start

def app_protocols_for_query(name: str, app: dict | None = None) -> list[str]:
    lookup_values = {normalize_app_lookup(name)}

    if app:
        lookup_values.add(normalize_app_lookup(app.get("name", "")))
        lookup_values.add(normalize_app_lookup(app.get("normalized_name", "")))

        for alias in app.get("aliases", []) or []:
            lookup_values.add(normalize_app_lookup(alias))

        process_name = app.get("process_name") or ""
        lookup_values.add(normalize_app_lookup(Path(process_name).stem))

    protocols: list[str] = []

    for key, values in APP_PROTOCOL_FALLBACKS.items():
        if any(key == value or key in value for value in lookup_values if value):
            protocols.extend(values)

    return protocols


def try_open_protocols(protocols: list[str]) -> bool:
    for protocol in protocols:
        try:
            os.startfile(protocol)
            return True
        except Exception:
            if open_via_cmd_start(protocol):
                return True

    return False


def known_app_model_to_dict(app) -> dict:
    return {
        "name": getattr(app, "name", None),
        "normalized_name": getattr(app, "normalized_name", None),
        "aliases": getattr(app, "aliases", None),
        "exe_path": getattr(app, "exe_path", None),
        "process_name": getattr(app, "process_name", None),
        "source": getattr(app, "source", None),
        "confidence": getattr(app, "confidence", None),
        "is_active": getattr(app, "is_active", True),
    }


def open_resolved_app_from_db(name: str) -> str | None:
    db: Session | None = None

    try:
        db = create_session()
        resolved = resolve_app_target(name, db)

        if not resolved.found or not resolved.app:
            return None

        app = resolved.app

        if resolved.requires_confirmation:
            return (
                f"Encontrei {app.name}, mas esse app precisa de confirmação antes de abrir. "
                f"Motivo: confiança baixa, fonte sensível ou possível ambiguidade."
            )

        app_dict = known_app_model_to_dict(app)
        exe_path = app.exe_path
        protocols = app_protocols_for_query(name, app_dict)

        if protocols and try_open_protocols(protocols):
            return f"Abrindo {app.name} pelo protocolo do sistema..."

        if not exe_path:
            return f"Encontrei {app.name}, mas ele não tem caminho salvo para abrir."

        path = Path(exe_path)

        if not path.exists():
            if protocols and try_open_protocols(protocols):
                return f"Abrindo {app.name} pelo protocolo do sistema..."

            return f"Encontrei {app.name}, mas o caminho salvo não existe mais: {exe_path}"

        errors = []

        if path.suffix.lower() == ".lnk":
            try:
                os.startfile(str(path))
                return f"Abrindo {app.name}..."
            except Exception as exc:
                errors.append(str(exc))

                if open_via_cmd_start(str(path)):
                    return f"Abrindo {app.name}..."

        try:
            subprocess.Popen([str(path)], shell=False)
            return f"Abrindo {app.name}..."
        except Exception as exc:
            errors.append(str(exc))

        try:
            os.startfile(str(path))
            return f"Abrindo {app.name}..."
        except Exception as exc:
            errors.append(str(exc))

        if open_via_cmd_start(str(path)):
            return f"Abrindo {app.name}..."

        if protocols and try_open_protocols(protocols):
            return f"Abrindo {app.name} pelo protocolo do sistema..."

        reason = errors[0] if errors else "erro desconhecido"

        return f"Encontrei {app.name}, mas falhei ao abrir: {reason}"

    except Exception as exc:
        print(f"Erro no resolver de apps: {exc}")
        return None

    finally:
        if db:
            db.close()


def close_resolved_app_from_db(name: str) -> str | None:
    db: Session | None = None

    try:
        db = create_session()
        resolved = resolve_app_target(name, db)

        if not resolved.found or not resolved.app:
            return None

        app = resolved.app
        process_name = app.process_name

        if not process_name:
            exe_path = app.exe_path

            if exe_path and Path(exe_path).suffix.lower() == ".exe":
                process_name = Path(exe_path).name

        if not process_name:
            return f"Encontrei {app.name}, mas não sei o processo para fechar com segurança."

        subprocess.call(["taskkill", "/IM", process_name, "/F"])

        return f"Fechando {app.name}..."

    except Exception as exc:
        print(f"Erro ao fechar app pelo resolver: {exc}")
        return None

    finally:
        if db:
            db.close()


def open_known_app_from_cache(name: str) -> str | None:
    app = find_known_app_in_cache(name)

    if not app:
        return None

    exe_path = app.get("exe_path")
    protocols = app_protocols_for_query(name, app)

    if protocols and try_open_protocols(protocols):
        return f"Abrindo {app.get('name')} pelo protocolo do sistema..."

    if not exe_path:
        return None

    path = Path(exe_path)

    if not path.exists():
        if protocols and try_open_protocols(protocols):
            return f"Abrindo {app.get('name')} pelo protocolo do sistema..."

        return f"Encontrei {app.get('name')}, mas o caminho salvo não existe mais: {exe_path}"

    errors = []

    if path.suffix.lower() == ".lnk":
        try:
            os.startfile(str(path))
            return f"Abrindo {app.get('name')} pelo atalho do Menu Iniciar..."
        except Exception as exc:
            errors.append(str(exc))

            if open_via_cmd_start(str(path)):
                return f"Abrindo {app.get('name')} pelo atalho do Menu Iniciar..."

    try:
        subprocess.Popen([str(path)], shell=False)
        return f"Abrindo {app.get('name')} pelo registro do Helix..."
    except Exception as exc:
        errors.append(str(exc))

    try:
        os.startfile(str(path))
        return f"Abrindo {app.get('name')} pelo registro do Helix..."
    except Exception as exc:
        errors.append(str(exc))

    if open_via_cmd_start(str(path)):
        return f"Abrindo {app.get('name')} pelo registro do Helix..."

    if protocols and try_open_protocols(protocols):
        return f"Abrindo {app.get('name')} pelo protocolo do sistema..."

    reason = errors[0] if errors else "erro desconhecido"

    return f"Encontrei {app.get('name')}, mas falhei ao abrir: {reason}"


def close_known_app_from_cache(name: str) -> str | None:
    app = find_known_app_in_cache(name)

    if not app:
        return None

    process_name = app.get("process_name")

    if not process_name:
        exe_path = app.get("exe_path")

        if exe_path and Path(exe_path).suffix.lower() == ".exe":
            process_name = Path(exe_path).name

    if not process_name:
        return f"Encontrei {app.get('name')}, mas não sei o nome do processo para fechar com segurança."

    subprocess.call(["taskkill", "/IM", process_name, "/F"])

    return f"Fechando {app.get('name')} pelo registro do Helix..."


def resolve_program_path(program: dict) -> str | None:
    path = program.get("path")

    if path and Path(path).exists():
        return path

    fallback_command = program.get("fallback_command")

    if fallback_command:
        command_path = shutil.which(fallback_command)

        if command_path:
            return command_path

    if path:
        return path

    return None

def open_program(program_name: str, program: dict) -> str:
    program_path = resolve_program_path(program)

    if not program_path:
        return f"Não encontrei o caminho do programa: {program_name}."

    args = program.get("args")

    try:
        if args:
            subprocess.Popen([program_path, *args])
        else:
            subprocess.Popen([program_path])

        return f"Abrindo {program_name}..."

    except Exception as exc:
        try:
            os.startfile(program_path)
            return f"Abrindo {program_name}..."
        except Exception:
            return f"Tentei abrir {program_name}, mas falhou: {exc}"


def open_app_target(clean_target: str, target_lower: str) -> str | None:
    resolved_app_result = open_resolved_app_from_db(clean_target)

    if resolved_app_result:
        return resolved_app_result

    known_app_result = open_known_app_from_cache(clean_target)

    if known_app_result:
        return known_app_result

    for program_name, program in PROGRAMS.items():
        if program_name in clean_target or program_name in target_lower:
            return open_program(program_name, program)

    return f"Não encontrei nenhum aplicativo salvo com o nome: {clean_target}"


def close_app_target(clean_target: str, target_lower: str) -> str | None:
    resolved_close_result = close_resolved_app_from_db(clean_target)

    if resolved_close_result:
        return resolved_close_result

    known_close_result = close_known_app_from_cache(clean_target)

    if known_close_result:
        return known_close_result

    for program_name, program in PROGRAMS.items():
        if (
            program_name in clean_target or program_name in target_lower
        ) and program.get("process"):
            subprocess.call(["taskkill", "/IM", program["process"], "/F"])
            return f"Fechando {program_name}..."

    return f"Não encontrei nenhum processo salvo para fechar: {clean_target}"