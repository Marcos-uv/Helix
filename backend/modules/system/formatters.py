from pathlib import Path

def bytes_to_gb(value: int | float) -> float:
    return round(value / (1024 ** 3), 2)

def get_disk_path() -> str:
    """
    Retorna o disco principal de forma segura.
    No Windows, normalmente será C:\\.
    Em Linux/Mac, será /.
    """
    if Path("C:\\").exists():
        return "C:\\"

    return "/"