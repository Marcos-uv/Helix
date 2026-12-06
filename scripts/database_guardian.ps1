param(
    [Parameter(Mandatory=$true)][string]$RunDirectory,
    [Parameter(Mandatory=$true)][int]$OwnerId,
    [Parameter(Mandatory=$true)][double]$OwnerCreated
)
$ErrorActionPreference = 'Stop'
$serviceName = 'postgresql-helix-18'
$owned = $false
$serviceProcess = $null
$failed = $false
$runRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\logs\lifecycle'))
$runPath = [IO.Path]::GetFullPath($RunDirectory)
if (-not $runPath.StartsWith($runRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Invalid lifecycle directory'
}

function Write-State([string]$status, [string]$message) {
    $content = @{status=$status; owned=$owned; message=$message; owner_pid=$OwnerId} | ConvertTo-Json
    $temporary = Join-Path $runPath 'status.tmp'
    [IO.File]::WriteAllText($temporary, $content, [Text.Encoding]::UTF8)
    Move-Item -LiteralPath $temporary -Destination (Join-Path $runPath 'status.json') -Force
}

function Owner-Alive {
    $owner = Get-Process -Id $OwnerId -ErrorAction SilentlyContinue
    if ($null -eq $owner) { return $false }
    $epoch = [DateTimeOffset]::new($owner.StartTime.ToUniversalTime()).ToUnixTimeMilliseconds() / 1000.0
    return [Math]::Abs($epoch - $OwnerCreated) -lt 0.1
}

try {
    if (-not (Owner-Alive)) { Write-State 'kept' 'Backend already exited'; exit 0 }
    $service = Get-Service -Name $serviceName
    if ($service.Status -eq 'Stopped') {
        # No startup-type change: that is a separate, deliberate machine setting.
        $owned = $true
        Start-Service -Name $serviceName
        $service.WaitForStatus('Running', [TimeSpan]::FromSeconds(30))
        $serviceProcess = (Get-CimInstance Win32_Service -Filter "Name='$serviceName'").ProcessId
    } elseif ($service.Status -ne 'Running') {
        throw 'Database service is transitioning; retry after it settles'
    }
    Write-State 'ready' 'Database service ready'
    # This process is independent of debugpy. Even a forced debugger stop
    # must first end the owner PID before this service may be stopped.
    while (Owner-Alive) { Start-Sleep -Milliseconds 300 }
} catch {
    $failed = $true
    Write-State 'error' 'Database controller failed; check the Windows service and authorization'
} finally {
    if ($owned) {
        # Never stop a database while its backend process is still alive.
        while (Owner-Alive) { Start-Sleep -Milliseconds 300 }
        try {
            $current = Get-CimInstance Win32_Service -Filter "Name='$serviceName'"
            if ($current.State -eq 'Running' -and $serviceProcess -and $current.ProcessId -eq $serviceProcess) {
                Stop-Service -Name $serviceName
                (Get-Service -Name $serviceName).WaitForStatus('Stopped', [TimeSpan]::FromSeconds(60))
                Write-State 'stopped' 'Backend exited; owned database stopped normally'
            } else {
                if (-not $failed) { Write-State 'kept' 'Database state changed; no stop requested' }
            }
        } catch {
            Write-State 'error' 'Backend exited but database shutdown was not confirmed; inspect the service'
        }
    } elseif (-not $failed -and -not (Owner-Alive)) {
        Write-State 'kept' 'Pre-existing database left running'
    }
}
