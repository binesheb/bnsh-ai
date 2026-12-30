# Run from a reviewed, pinned checkout. No elevation, downloads, or changes to the
# existing Windows AI Agent. Requires Python 3.11+ and authenticated GitHub CLI.
[CmdletBinding()]
param(
    [Parameter(Mandatory=$true)]
    [ValidateRange(1,2147483647)][int]$Issue,
    [switch]$RunOnce
)
$ErrorActionPreference = 'Stop'
$checkout = Split-Path $PSScriptRoot -Parent
$root = Join-Path $env:LOCALAPPDATA 'BNSH\pc-bridge'
$taskName = 'BNSH AI GitHub Bridge'
$state = Join-Path $root 'state'
$source = Join-Path $PSScriptRoot 'pc_bridge.py'
$worker = Join-Path $root 'pc_bridge.py'
$gh = (Get-Command gh.exe -CommandType Application -ErrorAction Stop).Source
$python = $null
$existing = Join-Path $env:LOCALAPPDATA 'BNSH\.venv\Scripts\python.exe'
if (Test-Path -LiteralPath $existing) { $python = $existing }
if (-not $python -and (Get-Command py.exe -ErrorAction SilentlyContinue)) {
    foreach ($minor in @('3.13','3.12','3.11')) {
        try {
            $candidate = & py.exe "-$minor" -I -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $candidate -and (Test-Path -LiteralPath $candidate)) {
                $python = "$candidate".Trim()
                break
            }
        } catch { continue }
    }
}
if (-not $python) { throw 'Install Python 3.11–3.13 or run the BNSH bootstrap first.' }
& $python -I -c "import sys; assert (3,11) <= sys.version_info[:2] < (3,14)"
if ($LASTEXITCODE -ne 0) { throw 'Unsupported Python version.' }

# Explicit one-time POC: preserve the installed worker and scheduled task.
if ($RunOnce) {
    if (Test-Path -LiteralPath (Join-Path $state 'STOP')) { throw 'Bridge is stopped.' }
    $onceState = Join-Path $state 'poc'
    & $python -I $source --issue $Issue --gh $gh --checkout $checkout --state $onceState --allow-test
    if ($LASTEXITCODE -ne 0) { throw 'One-time bridge poll failed. Inspect the local POC status file.' }
    $once = Get-Content -Raw -LiteralPath (Join-Path $onceState 'status.json') | ConvertFrom-Json
    Write-Host "BNSH PC bridge POC: $($once.status)"
    if ($once.status -notin @('completed','reported')) {
        throw 'The test result was not posted; inspect the GitHub issue approval and local status.'
    }
    Write-Host "Review the bounded result: https://github.com/binesheb/bnsh-ai/issues/$Issue"
    return
}

# The worker verifies the locally stored GitHub CLI login without changing the shell environment.
if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) {
    throw "Bridge already registered. Stop and unregister it before an explicitly approved update."
}
New-Item -ItemType Directory -Force -Path $root,$state | Out-Null
if (Test-Path -LiteralPath (Join-Path $state 'STOP')) {
    throw 'Bridge is stopped. Review the local stop marker before resuming.'
}
if (Test-Path -LiteralPath (Join-Path $state 'poll.lock')) {
    throw 'Existing poll lock. Review the local state before proceeding.'
}
Copy-Item -LiteralPath $source -Destination $worker -Force

# Validate a round of polling before adding the unattended task.
& $python -I $worker --issue $Issue --gh $gh --checkout $checkout --state $state
if ($LASTEXITCODE -ne 0) { throw 'Initial GitHub bridge check failed; verify gh auth login --hostname github.com --web as the owner, then retry. Scheduled task not created.' }
$initial = Get-Content -Raw -LiteralPath (Join-Path $state 'status.json') | ConvertFrom-Json
if ($initial.status -notin @('pending','hold','reject','completed','reported')) {
    throw 'Invalid or changed pairing issue; scheduled task not created.'
}

$pythonw = Join-Path (Split-Path $python -Parent) 'pythonw.exe'
if (-not (Test-Path -LiteralPath $pythonw)) { throw 'pythonw.exe not found.' }
# Windows paths cannot contain double quotes. Explicit quoting keeps paths with spaces intact.
$arguments = "-I `"$worker`" --issue $Issue --gh `"$gh`" --checkout `"$checkout`" --state `"$state`""
$action = New-ScheduledTaskAction -Execute $pythonw -Argument $arguments -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 5)
$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 4) -StartWhenAvailable
Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings | Out-Null
Write-Host "BNSH GitHub Bridge registered for the current signed-in Windows user."
Write-Host "Polls every five minutes while this user is signed in and the PC is awake."
Write-Host "GitHub: https://github.com/binesheb/bnsh-ai/issues/$Issue"
Write-Host "Status: $(Join-Path $state 'status.json')"

