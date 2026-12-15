"""Prepare the local model before the lifecycle entry point accepts chat traffic."""
import os
from pathlib import Path
import shutil
import subprocess
import time

import requests

from backend.ai.factory import get_default_provider_name
from backend.core.config import ProviderSettings

BASE_URL = "http://127.0.0.1:11434"


def server_ready(session):
    try:
        response = session.get(BASE_URL + "/api/version", timeout=2)
        return response.status_code == 200 and bool(response.json().get("version"))
    except (requests.RequestException, ValueError):
        return False


def start_server():
    executable = shutil.which("ollama")
    if not executable:
        candidate = Path(os.getenv("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
        if candidate.is_file():
            executable = str(candidate)
    if not executable:
        raise RuntimeError("Ollama não foi encontrado. Instale-o antes de escolher o modelo local.")
    environment = os.environ.copy()
    environment["OLLAMA_HOST"] = "127.0.0.1:11434"
    try:
        # The server stays independent of debugpy, like the Ollama tray app.
        # Never terminate a shared server when a backend debugging session ends.
        return subprocess.Popen([executable, "serve"], stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=environment,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError:
        raise RuntimeError("Não foi possível iniciar o servidor do Ollama.") from None


def model_key(model):
    return model if ":" in model else model + ":latest"


def prepare_selected_model(server_timeout=30, warmup_timeout=300):
    if get_default_provider_name() != "ollama":
        print("[Inicialização] GPT selecionado; etapa do Ollama dispensada.", flush=True)
        return {"provider": "openai"}
    # Load the local provider only when Ollama is selected.
    from backend.ai.ollama_provider import resolve_ollama_model
    model = resolve_ollama_model("auto")
    return prepare_local_model(model, server_timeout, warmup_timeout)


def prepare_local_model(model, server_timeout=30, warmup_timeout=300):
    """Validate a prospective local choice before committing central preferences."""
    with requests.Session() as session:
        session.trust_env = False  # Loopback must not use an HTTP proxy.
        process = None
        if not server_ready(session):
            print("[Inicialização] Iniciando o servidor do Ollama...", flush=True)
            process = start_server()
            deadline = time.monotonic() + server_timeout
            while not server_ready(session):
                if process.poll() is not None:
                    raise RuntimeError("O servidor do Ollama encerrou antes de ficar disponível.")
                if time.monotonic() >= deadline:
                    raise RuntimeError("O servidor do Ollama não ficou disponível no prazo.")
                time.sleep(0.3)
        else:
            print("[Inicialização] Servidor do Ollama já está disponível.", flush=True)
        try:
            response = session.get(BASE_URL + "/api/tags", timeout=10)
            response.raise_for_status()
            installed = response.json().get("models", [])
            names = {model_key(entry.get("name") or entry.get("model") or "") for entry in installed}
            if model_key(model) not in names:
                raise RuntimeError(f"O modelo {model} não está instalado. Instale-o com: ollama pull {model}")
            print(f"[Inicialização] Carregando {model}; a primeira carga pode levar alguns minutos...", flush=True)
            started = time.monotonic()
            response = session.post(BASE_URL + "/api/generate", json={
                "model": model, "prompt": "", "stream": False,
                "keep_alive": ProviderSettings().ollama_keep_alive,
            }, timeout=(5, warmup_timeout))
            response.raise_for_status()
            result = response.json()
            if not result.get("done"):
                raise RuntimeError("Ollama não confirmou o carregamento do modelo.")
            print(f"[Inicialização] Modelo local pronto em {time.monotonic() - started:.1f} segundos.", flush=True)
            return {"provider": "ollama", "model": model,
                    "server_started": process is not None,
                    "load_ms": round(result.get("load_duration", 0) / 1_000_000, 1)}
        except requests.Timeout:
            raise RuntimeError("Ollama excedeu o prazo de preparação. Confira a memória disponível e tente novamente.") from None
        except requests.RequestException:
            raise RuntimeError("Ollama falhou ao listar ou carregar o modelo. Confira o servidor e a memória disponível.") from None
        except (ValueError, TypeError, AttributeError):
            raise RuntimeError("Ollama retornou uma resposta inesperada durante a preparação.") from None
