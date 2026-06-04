from datetime import datetime
import time

import psutil

from backend.modules.system.formatters import bytes_to_gb, get_disk_path
from backend.modules.system.process_monitor import get_watched_processes_status
from backend.modules.system.storage_devices import get_storage_devices


CACHE_TTL = 2

_metrics_cache = {
    "timestamp": 0,
    "data": None,
}


def get_system_metrics() -> dict:
    current_time = time.time()

    if (
        _metrics_cache["data"] is not None
        and current_time - _metrics_cache["timestamp"] < CACHE_TTL
    ):
        return _metrics_cache["data"]

    memory = psutil.virtual_memory()
    disk = psutil.disk_usage(get_disk_path())
    boot_time = datetime.fromtimestamp(psutil.boot_time())

    data = {
        "cpu": {
            "percent": psutil.cpu_percent(interval=0.1),
            "cores_physical": psutil.cpu_count(logical=False),
            "cores_logical": psutil.cpu_count(logical=True),
        },
        "memory": {
            "percent": memory.percent,
            "used_gb": bytes_to_gb(memory.used),
            "total_gb": bytes_to_gb(memory.total),
            "available_gb": bytes_to_gb(memory.available),
        },
        "disk": {
            "percent": disk.percent,
            "used_gb": bytes_to_gb(disk.used),
            "total_gb": bytes_to_gb(disk.total),
            "free_gb": bytes_to_gb(disk.free),
        },
        "storage_devices": get_storage_devices(),
        "processes": get_watched_processes_status(),
        "uptime": {
            "boot_time": boot_time.strftime("%Y-%m-%d %H:%M:%S"),
        },
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    _metrics_cache["timestamp"] = current_time
    _metrics_cache["data"] = data

    return data