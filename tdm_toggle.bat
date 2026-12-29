@echo off
setlocal
set "SMC_TDM_SCRIPT=%~f0"
set "SMC_TDM_MODE=%~1"
set "SMC_TDM_ARCH=%~2"
powershell.exe -NoLogo -NoProfile -NonInteractive -Command "$text = [IO.File]::ReadAllText($env:SMC_TDM_SCRIPT); $body = [regex]::Split($text, '(?m)^# PowerShell\r?$')[1]; & ([scriptblock]::Create($body))"
exit /b %ERRORLEVEL%

# PowerShell
$ErrorActionPreference = 'Stop'

function Invoke-WithMutex($name, $action) {
    $mutex = New-Object Threading.Mutex($false, "Global\smc_util_${sid}_$name")
    try {
        try { [void]$mutex.WaitOne() } catch [Threading.AbandonedMutexException] {
            # A previous invocation exited while holding the mutex. We own it now.
        }
        try { & $action } finally { $mutex.ReleaseMutex() }
    } finally {
        $mutex.Dispose()
    }
}

$mode = $env:SMC_TDM_MODE
$arch = $env:SMC_TDM_ARCH
if (!$mode -or $mode -eq 'x86') {
    $arch = $mode
    $mode = 'toggle'
}
if (@('on', 'off', 'toggle') -notcontains $mode -or ($arch -and $arch -ne 'x86')) {
    throw 'Usage: tdm_toggle.bat [x86], tdm_on.bat [x86], or tdm_off.bat [x86]'
}
$exeName = 'smc_util.exe'
if ($arch -eq 'x86') { $exeName = 'smc_util_x86.exe' }
$exe = Join-Path (Split-Path -LiteralPath $env:SMC_TDM_SCRIPT) $exeName

$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$boot = (Get-WmiObject -Class Win32_OperatingSystem -Property LastBootUpTime).LastBootUpTime
if (!$boot) { throw 'Could not identify the current Windows boot' }
$state = Join-Path $env:LOCALAPPDATA 'smc_util'
[void][IO.Directory]::CreateDirectory($state)
$marker = Join-Path $state 'tdm_started'

if ($mode -eq 'toggle') {
    $double = Invoke-WithMutex press {
        $last = Join-Path $state 'powerbutton_pressed'
        $now = [long][Environment]::TickCount
        if ([IO.File]::Exists($last)) {
            $saved = [IO.File]::ReadAllText($last).Split('|')
            $previous = 0L
            if ($saved.Length -eq 2 -and $saved[0] -eq $boot -and
                [long]::TryParse($saved[1], [ref]$previous) -and
                $now -ge $previous -and $now - $previous -lt 1000) {
                [IO.File]::Delete($last)
                return $true
            }
        }
        [IO.File]::WriteAllText($last, "$boot|$now")
        return $false
    }
    if ($double) {
        & shutdown.exe /s /t 0
        if ($LASTEXITCODE) { throw 'Shutdown failed' }
        exit 0
    }
}

Invoke-WithMutex tdm {
    $enable = $mode -eq 'on' -or ($mode -eq 'toggle' -and
        !([IO.File]::Exists($marker) -and [IO.File]::ReadAllText($marker) -eq $boot))
    $mvhr = '00'
    if ($enable) { $mvhr = '01' }

    & $exe -k MVHR -w $mvhr
    if ($LASTEXITCODE) { throw 'MVHR write failed' }
    Start-Sleep -Seconds 1
    & $exe -k MVMR -w 02
    if ($LASTEXITCODE) { throw 'MVMR write failed' }
    Start-Sleep -Seconds 2

    if ($enable) {
        [IO.File]::WriteAllText($marker, $boot)
    } else {
        [IO.File]::Delete($marker)
    }
}
