#Requires -Version 5.1
$ErrorActionPreference='Stop'
Import-Module ($PSHOME + '/Modules/Microsoft.PowerShell.Utility')
Import-Module ($PSHOME + '/Modules/Microsoft.PowerShell.Management')
try {
    $state=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'current.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($state.format -ne 1 -or $state.release -notmatch '^[a-f0-9]{16}$') { throw 'invalid_installation' }
    $release=Join-Path $PSScriptRoot ('releases\' + $state.release)
    $env:PYTHONUTF8='1'
    & (Join-Path $release '.venv\Scripts\python.exe') -B (Join-Path $release 'setup_ui.py')
} catch {
    Add-Type -AssemblyName System.Windows.Forms
    [void][Windows.Forms.MessageBox]::Show('接続ツールを開けません。配布ZIPのInstall.cmdで導入状態を確認してください。','Neutrope Agent Bridge')
}
