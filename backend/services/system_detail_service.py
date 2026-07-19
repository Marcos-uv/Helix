from __future__ import annotations

import json
import os
import platform
import socket
import subprocess
from datetime import datetime
from typing import Any

import psutil


# Inicializa o contador não bloqueante do psutil. As leituras seguintes passam a
# representar o intervalo desde a chamada anterior, sem pausar a requisição.
psutil.cpu_percent(interval=None)


def _gb(value: float | int | None) -> float | None:
    if value is None:
        return None

    return round(float(value) / (1024 ** 3), 2)


def _mb(value: float | int | None) -> float | None:
    if value is None:
        return None

    return round(float(value) / (1024 ** 2), 2)


def _run_powershell(command: str) -> str | None:
    try:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                command,
            ],
            capture_output=True,
            text=True,
            timeout=4,
            encoding="utf-8",
            errors="ignore",
        )

        if result.returncode != 0:
            return None

        output = result.stdout.strip()

        return output or None

    except Exception:
        return None


def _get_windows_value(command: str) -> str | None:
    output = _run_powershell(command)

    if not output:
        return None

    lines = [
        line.strip()
        for line in output.splitlines()
        if line.strip()
    ]

    if not lines:
        return None

    return lines[0]


def get_system_identity() -> dict[str, Any]:
    hostname = socket.gethostname()

    os_caption = _get_windows_value(
        "(Get-CimInstance Win32_OperatingSystem).Caption"
    )

    os_version = _get_windows_value(
        "(Get-CimInstance Win32_OperatingSystem).Version"
    )

    motherboard = _get_windows_value(
        "(Get-CimInstance Win32_BaseBoard).Product"
    )

    motherboard_manufacturer = _get_windows_value(
        "(Get-CimInstance Win32_BaseBoard).Manufacturer"
    )

    bios_version = _get_windows_value(
        "(Get-CimInstance Win32_BIOS).SMBIOSBIOSVersion"
    )

    return {
        "hostname": hostname,
        "user": os.getenv("USERNAME") or os.getenv("USER") or None,
        "os": os_caption or platform.platform(),
        "os_version": os_version,
        "architecture": platform.machine(),
        "platform": platform.system(),
        "motherboard": motherboard,
        "motherboard_manufacturer": motherboard_manufacturer,
        "bios_version": bios_version,
    }


def get_uptime_info() -> dict[str, Any]:
    boot_timestamp = psutil.boot_time()
    boot_datetime = datetime.fromtimestamp(boot_timestamp)
    now = datetime.now()

    uptime_delta = now - boot_datetime
    total_seconds = int(uptime_delta.total_seconds())

    days = total_seconds // 86400
    hours = (total_seconds % 86400) // 3600
    minutes = (total_seconds % 3600) // 60

    if days > 0:
        uptime_text = f"{days}d {hours}h {minutes}min"
    elif hours > 0:
        uptime_text = f"{hours}h {minutes}min"
    else:
        uptime_text = f"{minutes}min"

    return {
        "boot_time": boot_datetime.strftime("%Y-%m-%d %H:%M:%S"),
        "uptime": uptime_text,
        "uptime_seconds": total_seconds,
    }


def get_cpu_info() -> dict[str, Any]:
    cpu_name = _get_windows_value(
        "(Get-CimInstance Win32_Processor).Name"
    )

    frequency = psutil.cpu_freq()

    return {
        "name": cpu_name or platform.processor() or "Processador detectado",
        "percent": psutil.cpu_percent(interval=0.2),
        "physical_cores": psutil.cpu_count(logical=False),
        "logical_cores": psutil.cpu_count(logical=True),
        "frequency_mhz": round(frequency.current, 0) if frequency else None,
        "max_frequency_mhz": round(frequency.max, 0) if frequency else None,
    }


def get_memory_info() -> dict[str, Any]:
    memory = psutil.virtual_memory()
    swap = psutil.swap_memory()

    ram_speed = _get_windows_value(
        "(Get-CimInstance Win32_PhysicalMemory | Select-Object -First 1).Speed"
    )

    ram_modules = _run_powershell(
        "(Get-CimInstance Win32_PhysicalMemory).Count"
    )

    try:
        module_count = int(ram_modules) if ram_modules else None
    except ValueError:
        module_count = None

    return {
        "total_gb": _gb(memory.total),
        "used_gb": _gb(memory.used),
        "available_gb": _gb(memory.available),
        "free_gb": _gb(memory.available),
        "percent": memory.percent,
        "swap_total_gb": _gb(swap.total),
        "swap_used_gb": _gb(swap.used),
        "swap_percent": swap.percent,
        "speed_mhz": int(ram_speed) if ram_speed and ram_speed.isdigit() else None,
        "modules": module_count,
    }


def get_gpu_info() -> dict[str, Any]:
    gpu_name = _get_windows_value(
        "(Get-CimInstance Win32_VideoController | Select-Object -First 1).Name"
    )

    driver_version = _get_windows_value(
        "(Get-CimInstance Win32_VideoController | Select-Object -First 1).DriverVersion"
    )

    adapter_ram = _get_windows_value(
        "(Get-CimInstance Win32_VideoController | Select-Object -First 1).AdapterRAM"
    )

    vram_gb = None

    try:
        if adapter_ram:
            vram_gb = round(int(adapter_ram) / (1024 ** 3), 2)
    except ValueError:
        vram_gb = None

    # Correção conhecida do Helix:
    # Windows/WMI pode reportar VRAM errada para RX 7600.
    if gpu_name and "rx 7600" in gpu_name.lower():
        vram_gb = 8

    return {
        "name": gpu_name or None,
        "driver": driver_version or None,
        "vram_gb": vram_gb,
        "usage_percent": None,
        "temperature_c": None,
        "note": (
            "Uso/temperatura da GPU dependem de sensor avançado na fase 2."
            if gpu_name
            else "GPU aguardando leitura avançada."
        ),
    }


def get_storage_info() -> list[dict[str, Any]]:
    storage_items: list[dict[str, Any]] = []

    for partition in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(partition.mountpoint)
        except PermissionError:
            continue
        except FileNotFoundError:
            continue

        storage_items.append(
            {
                "device": partition.device,
                "mount": partition.mountpoint,
                "label": partition.fstype or "Volume",
                "fstype": partition.fstype,
                "total_gb": _gb(usage.total),
                "used_gb": _gb(usage.used),
                "free_gb": _gb(usage.free),
                "percent": usage.percent,
            }
        )

    return storage_items


def _is_virtual_network_interface(name: str) -> bool:
    lowered = name.lower()

    blocked_terms = [
        "radmin",
        "vpn",
        "virtual",
        "vmware",
        "vbox",
        "virtualbox",
        "hyper-v",
        "loopback",
        "bluetooth",
        "teredo",
        "isatap",
        "npcap",
        "wintun",
        "tap",
    ]

    return any(term in lowered for term in blocked_terms)


def _network_priority(name: str) -> int:
    lowered = name.lower()

    if "ethernet" in lowered or "realtek" in lowered or "gbe" in lowered:
        return 100

    if "wi-fi" in lowered or "wifi" in lowered or "wireless" in lowered:
        return 90

    if "lan" in lowered:
        return 80

    return 10


def get_network_info() -> dict[str, Any]:
    counters = psutil.net_io_counters()

    hostname = socket.gethostname()

    local_ip = None
    active_interface = None

    try:
        stats = psutil.net_if_stats()
        addrs = psutil.net_if_addrs()

        candidates = []

        for name, stat in stats.items():
            if not stat.isup:
                continue

            if _is_virtual_network_interface(name):
                continue

            addresses = addrs.get(name, [])

            ipv4_addresses = [
                address.address
                for address in addresses
                if address.family == socket.AF_INET
                and not address.address.startswith("127.")
                and not address.address.startswith("169.254.")
            ]

            if not ipv4_addresses:
                continue

            candidates.append(
                {
                    "name": name,
                    "ip": ipv4_addresses[0],
                    "priority": _network_priority(name),
                }
            )

        candidates.sort(key=lambda item: item["priority"], reverse=True)

        if candidates:
            active_interface = candidates[0]["name"]
            local_ip = candidates[0]["ip"]

    except Exception:
        active_interface = None
        local_ip = None

    if not local_ip:
        try:
            local_ip = socket.gethostbyname(hostname)
        except Exception:
            local_ip = None

    return {
        "status": "Online" if local_ip else "Indisponível",
        "hostname": hostname,
        "interface": active_interface or "Não detectada",
        "ip": local_ip,
        "bytes_sent": counters.bytes_sent,
        "bytes_recv": counters.bytes_recv,
        "packets_sent": counters.packets_sent,
        "packets_recv": counters.packets_recv,
    }

def classify_process(name: str) -> str:
    lowered = name.lower()

    if "python" in lowered or "uvicorn" in lowered:
        return "Helix"

    if "ollama" in lowered:
        return "IA Local"

    if "postgres" in lowered:
        return "Banco"

    if (
        "opera" in lowered
        or "chrome" in lowered
        or "firefox" in lowered
        or "msedge" in lowered
        or "edge" in lowered
    ):
        return "Navegador"

    if (
        "code" in lowered
        or "cursor" in lowered
        or "dbeaver" in lowered
        or "git" in lowered
        or "node" in lowered
        or "npm" in lowered
    ):
        return "Desenvolvimento"

    if "discord" in lowered:
        return "Comunicação"

    if (
        "steam" in lowered
        or "epic" in lowered
        or "riot" in lowered
        or "battle.net" in lowered
        or "game" in lowered
    ):
        return "Jogo/Launcher"

    if (
        "system" in lowered
        or "svchost" in lowered
        or "explorer" in lowered
        or "taskmgr" in lowered
        or "dwm" in lowered
        or "audiodg" in lowered
        or "searchindexer" in lowered
    ):
        return "Sistema"

    if (
        "radeon" in lowered
        or "amd" in lowered
        or "adrenalin" in lowered
        or "msmpeng" in lowered
    ):
        return "Driver/Segurança"

    return "App"


def get_processes_info(limit: int = 14) -> list[dict[str, Any]]:
    processes: list[dict[str, Any]] = []

    logical_cores = psutil.cpu_count(logical=True) or 1

    ignored_processes = {
        "system idle process",
        "idle",
    }

    # Primeira passada: inicializa medição de CPU.
    for process in psutil.process_iter(["pid", "name"]):
        try:
            process.cpu_percent(interval=None)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    # Pequeno intervalo para a medição ficar menos delirante.
    psutil.cpu_percent(interval=0.15)

    for process in psutil.process_iter(
        ["pid", "name", "username", "cpu_percent", "memory_info", "status"]
    ):
        try:
            info = process.info

            name = info.get("name") or "processo"
            lowered_name = name.lower()

            if lowered_name in ignored_processes:
                continue

            memory_info = info.get("memory_info")
            memory_mb = _mb(memory_info.rss) if memory_info else 0

            raw_cpu = float(process.cpu_percent(interval=None) or 0)

            # No Windows/psutil, processo pode passar de 100% somando núcleos.
            # Aqui normalizamos para a escala humana 0-100%.
            normalized_cpu = raw_cpu / logical_cores
            normalized_cpu = max(0, min(100, normalized_cpu))

            category = classify_process(name)

            processes.append(
                {
                    "pid": info.get("pid"),
                    "name": name,
                    "cpu_percent": round(normalized_cpu, 1),
                    "raw_cpu_percent": round(raw_cpu, 1),
                    "memory_mb": memory_mb or 0,
                    "status": category,
                    "process_status": info.get("status") or "running",
                    "category": category,
                }
            )

        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    processes.sort(
        key=lambda item: (
            item.get("cpu_percent", 0) * 3
            + item.get("memory_mb", 0) / 512
        ),
        reverse=True,
    )

    return processes[:limit]


def _is_process_running(name_fragment: str) -> bool:
    fragment = name_fragment.lower()

    for process in psutil.process_iter(["name"]):
        try:
            name = process.info.get("name") or ""

            if fragment in name.lower():
                return True

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    return False


def get_readiness_info() -> dict[str, Any]:
    postgres_running = _is_process_running("postgres")
    ollama_running = _is_process_running("ollama")

    return {
        "backend": True,
        "postgresql": postgres_running,
        "database": postgres_running,
        "ollama": ollama_running,
        "tts": None,
        "web_access": None,
        "obsidian": None,
    }


def build_recommendations(
    cpu: dict[str, Any],
    memory: dict[str, Any],
    storage: list[dict[str, Any]],
    readiness: dict[str, Any],
) -> list[dict[str, str]]:
    recommendations: list[dict[str, str]] = []

    cpu_percent = float(cpu.get("percent") or 0)
    memory_percent = float(memory.get("percent") or 0)

    if cpu_percent >= 85:
        recommendations.append(
            {
                "level": "warning",
                "title": "CPU alta",
                "text": "O processador está com uso alto. Verifique processos pesados antes de abrir jogos ou tarefas exigentes.",
            }
        )

    if memory_percent >= 85:
        recommendations.append(
            {
                "level": "warning",
                "title": "RAM em atenção",
                "text": "A memória está muito usada. Se o Ollama estiver ativo, ele pode estar contribuindo bastante para esse consumo.",
            }
        )
    elif memory_percent >= 70:
        recommendations.append(
            {
                "level": "info",
                "title": "RAM moderada",
                "text": "A memória está em uso considerável. Ainda está aceitável, mas pode pesar com jogo, navegador e IA local ao mesmo tempo.",
            }
        )

    for disk in storage:
        percent = float(disk.get("percent") or 0)
        mount = disk.get("mount") or disk.get("device") or "Um disco"

        if percent >= 92:
            recommendations.append(
                {
                    "level": "critical",
                    "title": "Armazenamento crítico",
                    "text": f"{mount} está acima de 92% de uso. Recomendo priorizar limpeza nesse volume antes de instalar jogos, atualizar apps ou rodar tarefas pesadas.",
                }
            )
        elif percent >= 85:
            recommendations.append(
                {
                    "level": "warning",
                    "title": "Armazenamento quase cheio",
                    "text": f"{mount} está acima de 85% de uso. Ainda não é desastre, mas já está entrando na zona onde o Windows começa a fazer drama.",
                }
            )

    if readiness.get("ollama"):
        recommendations.append(
            {
                "level": "info",
                "title": "Ollama ativo",
                "text": "O modelo local parece estar ativo. Isso é bom para IA local, mas pode consumir bastante RAM.",
            }
        )

    if not recommendations:
        recommendations.append(
            {
                "level": "ok",
                "title": "Sistema nominal",
                "text": "Nenhum problema relevante foi detectado na leitura atual.",
            }
        )

    return recommendations


def calculate_system_status(
    cpu: dict[str, Any],
    memory: dict[str, Any],
    storage: list[dict[str, Any]],
) -> str:
    values = [
        float(cpu.get("percent") or 0),
        float(memory.get("percent") or 0),
    ]

    for disk in storage:
        values.append(float(disk.get("percent") or 0))

    worst = max(values) if values else 0

    if worst >= 92:
        return "Crítico"

    if worst >= 80:
        return "Atenção"

    return "Normal"


def get_system_detail() -> dict[str, Any]:
    identity = get_system_identity()
    uptime = get_uptime_info()
    cpu = get_cpu_info()
    memory = get_memory_info()
    gpu = get_gpu_info()
    storage = get_storage_info()
    network = get_network_info()
    processes = get_processes_info()
    readiness = get_readiness_info()

    status = calculate_system_status(cpu, memory, storage)

    recommendations = build_recommendations(
        cpu=cpu,
        memory=memory,
        storage=storage,
        readiness=readiness,
    )

    return {
        "system": identity,
        "identity": identity,
        "uptime": uptime,
        "cpu": cpu,
        "memory": memory,
        "gpu": gpu,
        "storage": storage,
        "network": network,
        "processes": processes,
        "readiness": readiness,
        "status": status,
        "recommendations": recommendations,
        "generated_at": datetime.now().isoformat(),
    }


def get_gpu_live_metrics() -> dict[str, Any]:
    """Lê contadores de desempenho da GPU expostos nativamente pelo Windows."""
    command = r"""
[PSCustomObject]@{
  engines = @(Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine -ErrorAction SilentlyContinue | Select-Object Name, UtilizationPercentage)
  adapters = @(Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUAdapterMemory -ErrorAction SilentlyContinue | Select-Object Name, DedicatedUsage)
} | ConvertTo-Json -Depth 4 -Compress
""".strip()

    output = _run_powershell(command)

    if not output:
        return {
            "usage_percent": None,
            "dedicated_usage_gb": None,
            "temperature_c": None,
        }

    try:
        data = json.loads(output)
        engines = data.get("engines") or []
        adapters = data.get("adapters") or []

        if isinstance(engines, dict):
            engines = [engines]

        if isinstance(adapters, dict):
            adapters = [adapters]

        relevant_engines = [
            engine
            for engine in engines
            if any(
                marker in str(engine.get("Name") or "").lower()
                for marker in ("engtype_3d", "engtype_compute")
            )
        ]

        usage = sum(
            float(engine.get("UtilizationPercentage") or 0)
            for engine in relevant_engines
        )
        dedicated_bytes = sum(
            float(adapter.get("DedicatedUsage") or 0)
            for adapter in adapters
        )

        return {
            "usage_percent": round(max(0, min(100, usage)), 1),
            "dedicated_usage_gb": _gb(dedicated_bytes),
            "temperature_c": None,
        }
    except (TypeError, ValueError, json.JSONDecodeError):
        return {
            "usage_percent": None,
            "dedicated_usage_gb": None,
            "temperature_c": None,
        }


def get_live_metrics() -> dict[str, Any]:
    """Snapshot leve para a animação do dashboard, sem inventário ou processos."""
    memory = psutil.virtual_memory()
    frequency = psutil.cpu_freq()
    network = psutil.net_io_counters()
    gpu = get_gpu_live_metrics()

    return {
        "cpu": {
            "percent": round(psutil.cpu_percent(interval=None), 1),
            "frequency_mhz": round(frequency.current, 0) if frequency else None,
            "physical_cores": psutil.cpu_count(logical=False),
            "logical_cores": psutil.cpu_count(logical=True),
        },
        "memory": {
            "percent": memory.percent,
            "total_gb": _gb(memory.total),
            "used_gb": _gb(memory.used),
            "available_gb": _gb(memory.available),
            "free_gb": _gb(memory.available),
        },
        "gpu": gpu,
        "network": {
            "bytes_sent": network.bytes_sent,
            "bytes_recv": network.bytes_recv,
            "packets_sent": network.packets_sent,
            "packets_recv": network.packets_recv,
        },
        "generated_at": datetime.now().isoformat(),
    }
