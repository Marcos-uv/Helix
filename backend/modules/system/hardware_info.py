import json
import subprocess


def get_hardware_info() -> dict:
    powershell_script = r"""
    $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
    $gpus = Get-CimInstance Win32_VideoController
    $ram = Get-CimInstance Win32_PhysicalMemory
    $board = Get-CimInstance Win32_BaseBoard | Select-Object -First 1
    $bios = Get-CimInstance Win32_BIOS | Select-Object -First 1
    $os = Get-CimInstance Win32_OperatingSystem | Select-Object -First 1
    $computer = Get-CimInstance Win32_ComputerSystem | Select-Object -First 1

    $ramModules = @()
    foreach ($module in $ram) {
        $ramModules += [PSCustomObject]@{
            manufacturer = $module.Manufacturer
            part_number = $module.PartNumber
            capacity_gb = [math]::Round($module.Capacity / 1GB, 2)
            speed_mhz = $module.Speed
            configured_speed_mhz = $module.ConfiguredClockSpeed
            bank = $module.BankLabel
            slot = $module.DeviceLocator
        }
    }

    $gpuList = @()
    foreach ($gpu in $gpus) {
        $gpuList += [PSCustomObject]@{
            name = $gpu.Name
            adapter_ram_gb = if ($gpu.AdapterRAM) {
                [math]::Round($gpu.AdapterRAM / 1GB, 2)
            } else {
                $null
            }
            driver_version = $gpu.DriverVersion
            video_processor = $gpu.VideoProcessor
        }
    }

    [PSCustomObject]@{
        cpu = [PSCustomObject]@{
            name = $cpu.Name
            manufacturer = $cpu.Manufacturer
            cores = $cpu.NumberOfCores
            logical_processors = $cpu.NumberOfLogicalProcessors
            max_clock_mhz = $cpu.MaxClockSpeed
        }

        gpu = $gpuList

        memory = [PSCustomObject]@{
            total_gb = [math]::Round($computer.TotalPhysicalMemory / 1GB, 2)
            modules = $ramModules
        }

        motherboard = [PSCustomObject]@{
            manufacturer = $board.Manufacturer
            product = $board.Product
            serial_number = $board.SerialNumber
        }

        bios = [PSCustomObject]@{
            manufacturer = $bios.Manufacturer
            version = $bios.SMBIOSBIOSVersion
            release_date = $bios.ReleaseDate
        }

        operating_system = [PSCustomObject]@{
            name = $os.Caption
            version = $os.Version
            build_number = $os.BuildNumber
            architecture = $os.OSArchitecture
        }

        computer = [PSCustomObject]@{
            manufacturer = $computer.Manufacturer
            model = $computer.Model
            system_type = $computer.SystemType
        }
    } | ConvertTo-Json -Depth 8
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
            timeout=10,
            encoding="utf-8",
            errors="ignore",
        )

        if result.returncode != 0 or not result.stdout.strip():
            return {
                "available": False,
                "error": result.stderr.strip() or "Não foi possível ler o hardware.",
            }

        data = json.loads(result.stdout)

        return {
            "available": True,
            **data,
        }

    except Exception as exc:
        return {
            "available": False,
            "error": str(exc),
        }