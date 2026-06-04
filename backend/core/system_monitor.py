"""
Este módulo é o ponto central para acessar todas as funcionalidades relacionadas à análise e monitoramento do sistema. 

Ele importa funções de vários submódulos especializados, como análise de saúde do sistema, informações de hardware, monitoramento de processos e auditoria de armazenamento.

A lógica real foi movida para backend/modules/system/.
Este arquivo existe para manter imports antigos funcionando.
"""

from backend.modules.system.system_metrics import get_system_metrics
from backend.modules.system.health_analyzer import (
    analyze_system_health,
    get_system_diagnostic,
)
from backend.modules.system.hardware_info import get_hardware_info
from backend.modules.system.storage_devices import get_storage_devices
from backend.modules.system.storage_scanner import (
    get_folder_size,
    is_reparse_point,
    safe_is_dir,
    safe_is_file,
    scan_storage_usage,
    scan_drive_top_level,
    scan_storage_map,
    scan_drive_root_files,
)
from backend.modules.system.storage_audit import (
    evaluate_storage_audit,
    scan_full_storage_audit,
)
from backend.modules.system.pc_checkup import run_automatic_pc_checkup
from backend.modules.system.formatters import (
    bytes_to_gb,
    get_disk_path,
)
from backend.modules.system.process_monitor import (
    WATCHED_PROCESSES,
    get_running_processes,
    get_watched_processes_status,
)


# Aliases antigos, caso algum arquivo ainda use os nomes com underline.
_bytes_to_gb = bytes_to_gb
_get_disk_path = get_disk_path
_is_reparse_point = is_reparse_point
_safe_is_dir = safe_is_dir
_safe_is_file = safe_is_file
_get_folder_size = get_folder_size
_get_running_processes = get_running_processes
_get_watched_processes_status = get_watched_processes_status