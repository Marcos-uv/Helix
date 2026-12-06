# Test doubles only: no real service or process control is performed.
param([string]$RunDirectory, [ValidateSet('Stopped','Running','Replaced','Failed')][string]$Scenario)
$global:events = [Collections.Generic.List[string]]::new()
$global:checks = 0
$global:serviceState = if ($Scenario -eq 'Running') { 'Running' } else { 'Stopped' }
function Get-Process {
    param($Id, $ErrorAction)
    if ($Id -ne 999999) { throw 'Unexpected owner id' }
    $global:checks++
    if ($global:checks -gt 3) {
        if (-not $global:events.Contains('owner-exited')) { $global:events.Add('owner-exited') }
        return $null
    }
    return [pscustomobject]@{ StartTime = [DateTimeOffset]::FromUnixTimeSeconds(1700000000).UtcDateTime }
}
function Get-Service {
    param($Name)
    if ($Name -ne 'postgresql-helix-18') { throw 'Unexpected service name' }
    $result = [pscustomobject]@{ Status = $global:serviceState }
    $result | Add-Member -MemberType ScriptMethod -Name WaitForStatus -Value {param($Status,$Timeout)}
    return $result
}
function Start-Service {
    param($Name)
    if ($Scenario -eq 'Failed') { throw 'Mock start denied' }
    $global:events.Add('start')
    $global:serviceState = 'Running'
}
function Stop-Service {
    param($Name)
    if (-not $global:events.Contains('owner-exited')) { throw 'Stopped before owner exited' }
    $global:events.Add('stop')
    $global:serviceState = 'Stopped'
}
function Get-CimInstance {
    param($ClassName,$Filter)
    $process = if ($Scenario -eq 'Replaced' -and $global:checks -gt 3) { 456 } else { 123 }
    return [pscustomobject]@{State=$global:serviceState; ProcessId=$process}
}
function Start-Sleep { param($Milliseconds) }
& (Join-Path $PSScriptRoot '..\scripts\database_guardian.ps1') -RunDirectory $RunDirectory -OwnerId 999999 -OwnerCreated 1700000000
[IO.File]::WriteAllText((Join-Path $RunDirectory 'events.json'), (ConvertTo-Json -InputObject @($global:events)), [Text.Encoding]::UTF8)
