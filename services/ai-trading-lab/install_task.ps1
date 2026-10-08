# Registers a per-user scheduled task that starts the autonomous trader at logon.
# Remove with: Unregister-ScheduledTask -TaskName "IA Trader (ai-trading-lab)" -Confirm:$false
$ErrorActionPreference = "Stop"
$serviceRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$startScript = Join-Path $serviceRoot "start.ps1"
$taskName = "IA Trader (ai-trading-lab)"

$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File `"$startScript`"" `
    -WorkingDirectory $serviceRoot
# Give Ollama and MetaTrader time to start after logon.
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
$trigger.Delay = "PT2M"
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Minutes 10) `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 5) `
    -MultipleInstances IgnoreNew

Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger `
    -Settings $settings -Description "Autonomous Ollama trader on the Weltrade demo account (services/ai-trading-lab)." `
    -Force | Out-Null
Write-Output "Scheduled task registered: $taskName"
