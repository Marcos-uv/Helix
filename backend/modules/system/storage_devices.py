import json
import subprocess


def get_storage_devices() -> list[dict]:
    """
    Busca os dispositivos físicos de armazenamento no Windows.

    Retorna separado:
    - NVMe
    - SSD
    - HDD

    Também tenta associar volumes/letras como C:, D:, E: etc.
    """
    powershell_script = r"""
    $devices = Get-PhysicalDisk | ForEach-Object {
        $physical = $_
        $disk = Get-Disk -Number $physical.DeviceId -ErrorAction SilentlyContinue

        $volumes = @()

        if ($disk) {
            $partitions = Get-Partition -DiskNumber $disk.Number -ErrorAction SilentlyContinue

            foreach ($partition in $partitions) {
                $volume = $partition | Get-Volume -ErrorAction SilentlyContinue

                if ($volume -and $volume.DriveLetter) {
                    $volumes += [PSCustomObject]@{
                        drive_letter = "$($volume.DriveLetter):"
                        label = $volume.FileSystemLabel
                        file_system = $volume.FileSystem
                        size_gb = [math]::Round($volume.Size / 1GB, 2)
                        free_gb = [math]::Round($volume.SizeRemaining / 1GB, 2)
                        used_percent = if ($volume.Size -gt 0) {
                            [math]::Round((($volume.Size - $volume.SizeRemaining) / $volume.Size) * 100, 2)
                        } else {
                            0
                        }
                    }
                }
            }
        }

        [PSCustomObject]@{
            name = $physical.FriendlyName
            media_type = "$($physical.MediaType)"
            bus_type = "$($physical.BusType)"
            health_status = "$($physical.HealthStatus)"
            operational_status = "$($physical.OperationalStatus)"
            size_gb = [math]::Round($physical.Size / 1GB, 2)
            volumes = $volumes
        }
    }

    $devices | ConvertTo-Json -Depth 6
    """

    try:
        result = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                powershell_script,
            ],
            capture_output=True,
            text=True,
            timeout=8,
            encoding="utf-8",
            errors="ignore",
        )

        if result.returncode != 0 or not result.stdout.strip():
            return []

        data = json.loads(result.stdout)

        if isinstance(data, dict):
            data = [data]

        devices = []

        for device in data:
            media_type = str(device.get("media_type", "")).upper()
            bus_type = str(device.get("bus_type", "")).upper()

            if bus_type == "NVME":
                kind = "NVMe"
            elif media_type == "HDD":
                kind = "HDD"
            elif media_type == "SSD":
                kind = "SSD"
            else:
                kind = "Desconhecido"

            volumes = device.get("volumes") or []

            if isinstance(volumes, dict):
                volumes = [volumes]

            devices.append(
                {
                    "name": device.get("name"),
                    "media_type": device.get("media_type"),
                    "bus_type": device.get("bus_type"),
                    "kind": kind,
                    "health_status": device.get("health_status"),
                    "operational_status": device.get("operational_status"),
                    "size_gb": device.get("size_gb"),
                    "volumes": volumes,
                }
            )

        return devices

    except Exception as exc:
        print(f"Erro ao buscar dispositivos de armazenamento: {exc}")
        return []