Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
Import-Module ($PSHOME + '/Modules/Microsoft.PowerShell.Utility')
Import-Module ($PSHOME + '/Modules/Microsoft.PowerShell.Management')
function Get-NwabSha([string]$Path) { (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Read-NwabPackage([string]$PackageRoot) {
    $manifestPath = Join-Path $PackageRoot 'package.json'
    $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($manifest.format -ne 1 -or $manifest.version -notmatch '^\d+\.\d+\.\d+$') { throw 'package_invalid' }
    $required = @('Install.cmd','Install-Connector.ps1','Connector.Install.psm1','Run-Nwab.ps1','Open-Nwab.ps1','Start-Nwab.cmd','README.md','LICENSE.txt','THIRD-PARTY.md','payload/.connector-layout.json','payload/requirements-windows.lock','payload/bridge.py','payload/contracts.py','payload/diagnose.py','payload/launch.py','payload/manage.py','payload/server.py','payload/setup_lock.py','payload/setup_ui.py','payload/vault.py')
    if (@(Compare-Object $required @($manifest.files.PSObject.Properties.Name)).Count -ne 0) { throw 'package_file_list_invalid' }
    foreach ($file in $manifest.files.PSObject.Properties) {
        if ($file.Name -notmatch '^(payload/)?[A-Za-z0-9_.-]+$' -or $file.Value -notmatch '^[a-f0-9]{64}$') { throw 'package_invalid' }
        $path = Join-Path $PackageRoot $file.Name
        if (-not (Test-Path -LiteralPath $path -PathType Leaf) -or (Get-NwabSha $path) -ne $file.Value) { throw 'package_hash_mismatch' }
    }
    return $manifest
}
function Invoke-NwabDownload([string]$Url, [string]$Destination) {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Add-Type -AssemblyName System.Net.Http
    $client = New-Object Net.Http.HttpClient
    $client.Timeout = [TimeSpan]::FromSeconds(120)
    try {
        $task = $client.GetByteArrayAsync($Url)
        while (-not $task.IsCompleted) {
            Start-Sleep -Milliseconds 100
            if ('System.Windows.Forms.Application' -as [type]) { [Windows.Forms.Application]::DoEvents() }
        }
        [IO.File]::WriteAllBytes($Destination, $task.GetAwaiter().GetResult())
    } finally { $client.Dispose() }
}
function Invoke-NwabProcess([string]$Exe, [string[]]$Arguments) {
    $info = New-Object Diagnostics.ProcessStartInfo
    $info.FileName=$Exe; $info.UseShellExecute=$false; $info.CreateNoWindow=$true
    $info.RedirectStandardOutput=$true; $info.RedirectStandardError=$true
    $info.Arguments = (($Arguments | ForEach-Object { '"' + ($_ -replace '(\\*)"', '$1$1\"' -replace '(\\+)$', '$1$1') + '"' }) -join ' ')
    $process = New-Object Diagnostics.Process
    $process.StartInfo=$info
    try {
        [void]$process.Start()
        $stdout=$process.StandardOutput.ReadToEndAsync(); $stderr=$process.StandardError.ReadToEndAsync()
        $deadline = [DateTime]::UtcNow.AddMinutes(5)
        while (-not $process.WaitForExit(100)) {
            if ([DateTime]::UtcNow -gt $deadline) { $process.Kill(); throw 'dependency_setup_timeout' }
            if ('System.Windows.Forms.Application' -as [type]) { [Windows.Forms.Application]::DoEvents() }
        }
        [void]$stdout.Result; [void]$stderr.Result
        if ($process.ExitCode -ne 0) { throw 'dependency_or_runtime_setup_failed' }
    } finally { $process.Dispose() }
}
function Install-NwabPackage {
    param([string]$PackageRoot, [string]$InstallRoot, [scriptblock]$Progress = {})
    $PackageRoot = [IO.Path]::GetFullPath($PackageRoot)
    $InstallRoot = [IO.Path]::GetFullPath($InstallRoot)
    $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    $mutex = New-Object Threading.Mutex($false, ('Local\NWAB-package-install-' + $sid))
    $locked = $false
    try {
        try { $locked = $mutex.WaitOne(0) } catch [Threading.AbandonedMutexException] { $locked = $true }
        if (-not $locked) { throw 'installer_already_open' }
        & $Progress '配布ファイルを確認しています。'
        if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64' -or $env:PROCESSOR_ARCHITEW6432 -eq 'ARM64') { throw 'windows_x64_required' }
        $manifest = Read-NwabPackage $PackageRoot
        $packageHash = Get-NwabSha (Join-Path $PackageRoot 'package.json')
        $id = [Guid]::NewGuid().ToString('N').Substring(0,16)
        $release = Join-Path $InstallRoot ('releases\' + $id)
        $currentPath = Join-Path $InstallRoot 'current.json'
        # Once configured, the launcher is an immutable compatibility interface.
        foreach ($name in @('Run-Nwab.ps1','Open-Nwab.ps1','Start-Nwab.cmd')) {
            $existing = Join-Path $InstallRoot $name
            if ((Test-Path -LiteralPath $existing) -and (Get-NwabSha $existing) -ne $manifest.files.$name) { throw 'launcher_changed_review_required' }
        }
        if (Test-Path -LiteralPath $currentPath) {
            $current = Get-Content -LiteralPath $currentPath -Raw -Encoding UTF8 | ConvertFrom-Json
            if ($current.package_sha256 -eq $packageHash) { return 'already_installed' }
        }
        if (Test-Path -LiteralPath $release) { throw 'incomplete_release_retained' }
        New-Item -ItemType Directory -Path $release -Force | Out-Null
        foreach ($file in $manifest.files.PSObject.Properties) {
            if ($file.Name.StartsWith('payload/')) {
                Copy-Item -LiteralPath (Join-Path $PackageRoot $file.Name) -Destination (Join-Path $release $file.Name.Substring(8))
            }
        }
        # Fixed official CPython runtime. Never changes PATH, registry or another Python install.
        $runtime = Join-Path $InstallRoot 'runtimes\python-3.14.7'
        $python = Join-Path $runtime 'python.exe'
        if (-not (Test-Path -LiteralPath (Join-Path $runtime '.ready'))) {
            $preparing = Join-Path $runtime '.preparing'
            if ((Test-Path -LiteralPath $runtime) -and -not (Test-Path -LiteralPath $preparing)) { throw 'unknown_runtime_directory' }
            New-Item -ItemType Directory -Path $runtime -Force | Out-Null
            [IO.File]::WriteAllText($preparing, 'NWAB dedicated runtime')
            $archive = Join-Path $runtime 'python.zip'
            & $Progress '専用Python 3.14.7をpython.orgから取得しています（約37MB）。'
            Invoke-NwabDownload 'https://www.python.org/ftp/python/3.14.7/python-3.14.7-amd64.zip' $archive
            if ((Get-NwabSha $archive) -ne 'ac1a727a71738e11de80b76e975f9b8a258aea6412bfc31696b929d59c6aafd0') { throw 'python_hash_mismatch' }
            Add-Type -AssemblyName System.IO.Compression.FileSystem
            $zip = [IO.Compression.ZipFile]::OpenRead($archive)
            try {
                foreach ($entry in $zip.Entries) {
                    $target = [IO.Path]::GetFullPath((Join-Path $runtime $entry.FullName))
                    if (-not $target.StartsWith($runtime + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { throw 'runtime_path_invalid' }
                    if ($entry.Name) {
                        [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($target)) | Out-Null
                        [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $target, $true)
                    } else { [IO.Directory]::CreateDirectory($target) | Out-Null }
                    if ('System.Windows.Forms.Application' -as [type]) { [Windows.Forms.Application]::DoEvents() }
                }
            } finally { $zip.Dispose() }
            Invoke-NwabProcess $python @('-I','-c','import sys, tkinter, venv; assert sys.version_info[:3] == (3,14,7); r=tkinter.Tk(); r.withdraw(); r.destroy()')
            [IO.File]::WriteAllText((Join-Path $runtime '.ready'), '3.14.7')
            Remove-Item -LiteralPath $archive
        }
        & $Progress 'この版専用の環境と固定依存を準備しています。既存の登録は変更しません。'
        Invoke-NwabProcess $python @('-I','-m','venv',(Join-Path $release '.venv'))
        $venv = Join-Path $release '.venv\Scripts\python.exe'
        Invoke-NwabProcess $venv @('-I','-m','pip','--isolated','install','--disable-pip-version-check','--no-cache-dir','--only-binary=:all:','--require-hashes','--index-url','https://pypi.org/simple','-r',(Join-Path $release 'requirements-windows.lock'))
        Invoke-NwabProcess $venv @('-I','-c','import mcp, httpx, jsonschema, win32cred, tkinter; r=tkinter.Tk(); r.withdraw(); r.destroy()')
        foreach ($name in @('Run-Nwab.ps1','Open-Nwab.ps1','Start-Nwab.cmd')) {
            $target = Join-Path $InstallRoot $name
            if (-not (Test-Path -LiteralPath $target)) { Copy-Item -LiteralPath (Join-Path $PackageRoot $name) -Destination $target }
        }
        foreach ($name in @('README.md','LICENSE.txt','THIRD-PARTY.md')) { Copy-Item -LiteralPath (Join-Path $PackageRoot $name) -Destination (Join-Path $InstallRoot $name) -Force }
        # Pointer switch is last and atomic. Failed preparation leaves the previous release selected.
        $next = Join-Path $InstallRoot ('current-' + [Guid]::NewGuid().ToString('N') + '.tmp')
        $state = @{ format=1; release=$id; version=$manifest.version; package_sha256=$packageHash } | ConvertTo-Json -Compress
        [IO.File]::WriteAllText($next, $state, (New-Object Text.UTF8Encoding($false)))
        if (Test-Path -LiteralPath $currentPath) {
            [IO.File]::Replace($next, $currentPath, (Join-Path $InstallRoot ('previous-' + [Guid]::NewGuid().ToString('N') + '.json')))
        } else { [IO.File]::Move($next, $currentPath) }
        return 'installed'
    } finally {
        if ($locked) { $mutex.ReleaseMutex() }
        $mutex.Dispose()
    }
}
Export-ModuleMember -Function Install-NwabPackage,Read-NwabPackage
