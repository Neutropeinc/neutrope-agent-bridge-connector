#Requires -Version 5.1
param([Parameter(Mandatory=$true)][ValidatePattern('^[a-z][a-z0-9-]{0,47}$')][string]$Site,
      [switch]$EnablePageWrites, [switch]$BasicGateway)
$ErrorActionPreference='Stop'
Import-Module ($PSHOME + '/Modules/Microsoft.PowerShell.Utility')
Import-Module ($PSHOME + '/Modules/Microsoft.PowerShell.Management')
try {
    $state = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'current.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($state.format -ne 1 -or $state.release -notmatch '^[a-f0-9]{16}$') { exit 1 }
    $release = Join-Path $PSScriptRoot ('releases\' + $state.release)
    $env:PYTHONUTF8='1'
    [Console]::InputEncoding = New-Object Text.UTF8Encoding($false)
    [Console]::OutputEncoding = New-Object Text.UTF8Encoding($false)
    $nwabExtraArgs = @()
    if ($EnablePageWrites) { $nwabExtraArgs += '--enable-page-writes' }
    if ($BasicGateway) { $nwabExtraArgs += '--basic-gateway' }
    & (Join-Path $release '.venv\Scripts\python.exe') -B (Join-Path $release 'server.py') --site $Site @nwabExtraArgs
    exit $LASTEXITCODE
} catch { exit 1 }
