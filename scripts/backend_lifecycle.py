"""Debug entry point: database -> selected AI readiness -> backend -> database release.

Run without --smoke-test for normal debugging. The elevated service guardian
outlives this process, so debugger termination cannot bypass its cleanup.
"""
import argparse
import asyncio
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from uuid import uuid4

import psutil
import psycopg2
from psycopg2.extensions import parse_dsn

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
RUNS = ROOT / "logs" / "lifecycle"
SERVICE = "postgresql-helix-18"


def database_url():
    # Match database.py's project .env precedence, without printing credentials.
    values = {}
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip().strip('"').strip("'")
    url = values.get("DATABASE_URL") or os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("Configure DATABASE_URL no .env antes do teste.")
    return url


def database_ready(url):
    connection = None
    try:
        connection = psycopg2.connect(url, connect_timeout=2)
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            return cursor.fetchone() == (1,)
    except psycopg2.Error:
        return False
    finally:
        if connection is not None:
            connection.close()


def manageable_database(url):
    settings = parse_dsn(url)
    return settings.get("host", "localhost").lower() in {"localhost", "127.0.0.1", "::1"} and settings.get("port", "5432") == "5433"


def read_state(run):
    try:
        return json.loads((run / "status.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def start_guardian(run):
    # Only this fixed service helper is elevated; no credentials are passed.
    def quote(value):
        return "'" + str(value).replace("'", "''") + "'"

    script = ROOT / "scripts" / "database_guardian.ps1"
    owner_created = str(psutil.Process(os.getpid()).create_time())
    arguments = ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                 f'"{script}"', "-RunDirectory", f'"{run}"',
                 "-OwnerId", str(os.getpid()), "-OwnerCreated", owner_created]
    # Windows Start-Process joins ArgumentList; quote paths containing spaces.
    command = "$ErrorActionPreference='Stop'; Start-Process -FilePath powershell.exe -Verb RunAs -WindowStyle Hidden -ArgumentList @("
    command += ",".join(quote(value) for value in arguments) + ")"
    result = subprocess.run(["powershell", "-NoProfile", "-Command", command],
                            capture_output=True, text=True,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        raise RuntimeError("A autorização do Windows não foi concedida ou o controlador não iniciou.")


def ensure_database(url, timeout=60):
    if database_ready(url):
        print("[Inicialização] Banco já estava disponível; será mantido ligado.", flush=True)
        return None
    if os.name != "nt" or not manageable_database(url):
        raise RuntimeError("Banco indisponível. O teste só gerencia o PostgreSQL local na porta 5433.")
    run = RUNS / uuid4().hex
    run.mkdir(parents=True)
    print("[Inicialização] Solicitando autorização do Windows para o banco...", flush=True)
    start_guardian(run)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        state = read_state(run)
        if state.get("status") == "error":
            raise RuntimeError(state.get("message", "Falha ao iniciar o serviço do banco."))
        if state.get("status") == "ready" and database_ready(url):
            print("[Inicialização] Banco pronto. " + ("Será encerrado após o backend." if state.get("owned") else "Já estava ligado e será preservado."), flush=True)
            return run
        time.sleep(0.3)
    # The guardian also sees this marker after the owner process has exited.
    raise RuntimeError("O banco não ficou disponível no prazo. Confira o serviço e as credenciais.")


def port_in_use(port):
    with socket.socket() as probe:
        probe.settimeout(0.5)
        return probe.connect_ex(("127.0.0.1", port)) == 0


async def serve(port, smoke_test):
    import uvicorn
    from backend.core.database import engine

    server = uvicorn.Server(uvicorn.Config("backend.main:app", host="127.0.0.1", port=port,
                                         timeout_graceful_shutdown=30))

    async def stop_after_startup():
        while not server.started and not server.should_exit:
            await asyncio.sleep(0.1)
        if server.started:
            print("[Teste] Backend pronto; encerramento normal em 3 segundos.", flush=True)
            await asyncio.sleep(3)
            server.should_exit = True

    timer = asyncio.create_task(stop_after_startup()) if smoke_test else None
    try:
        await server.serve()
        return server.started
    finally:
        if timer:
            timer.cancel()
            await asyncio.gather(timer, return_exceptions=True)
        engine.dispose()
        print("[Encerramento] Backend encerrado; conexões do banco liberadas.", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8001)
    parser.add_argument("--smoke-test", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Porta inválida")
    os.chdir(ROOT)
    try:
        if port_in_use(args.port):
            raise RuntimeError(f"A porta {args.port} já está ocupada. Pare o backend anterior antes deste teste.")
        ensure_database(database_url())
        from scripts.ollama_startup import prepare_selected_model
        prepare_selected_model()
        print("[Inicialização] Iniciando o backend; provedor de IA não interfere no banco.", flush=True)
        if not asyncio.run(serve(args.port, args.smoke_test)):
            raise RuntimeError("O backend não concluiu a inicialização.")
    except (RuntimeError, psycopg2.Error) as exc:
        # Do not leak DSN/password or raw database exceptions into the terminal.
        message = str(exc) if isinstance(exc, RuntimeError) else "Não foi possível consultar a configuração do banco."
        print(f"[Inicialização] {message}", flush=True)
        return 1
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
