#Requires -Version 5.1
$ErrorActionPreference = 'Stop'
Import-Module ($PSHOME + '/Modules/Microsoft.PowerShell.Utility')
Import-Module ($PSHOME + '/Modules/Microsoft.PowerShell.Management')
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Import-Module (Join-Path $PSScriptRoot 'Connector.Install.psm1') -Force
$form = New-Object Windows.Forms.Form
$form.Text = 'Neutrope Agent Bridge 接続ツールの導入・更新'
$form.Size = New-Object Drawing.Size(700,370)
$form.StartPosition = 'CenterScreen'
$label = New-Object Windows.Forms.Label
$label.Location = New-Object Drawing.Point(20,20)
$label.Size = New-Object Drawing.Size(640,125)
$label.Text = "Windows 10/11 (64bit) 専用。Codex／Claude Codeを閉じてから進めてください。`r`n専用Pythonと依存を必要時にpython.org／PyPIから取得します。`r`n既存のPython・PATH・資格情報・クライアント設定は変更しません。`r`nインストール後に接続先を選び、トークンを一度だけ登録します。"
$form.Controls.Add($label)
$status = New-Object Windows.Forms.Label
$status.Location = New-Object Drawing.Point(20,145)
$status.Size = New-Object Drawing.Size(640,70)
$status.Text = '準備できたら「導入・更新」を押してください。ダウンロードへの同意を兼ねます。'
$form.Controls.Add($status)
$install = New-Object Windows.Forms.Button
$install.Text = '導入・更新'; $install.Location = New-Object Drawing.Point(20,235); $install.Size = New-Object Drawing.Size(160,35)
$open = New-Object Windows.Forms.Button
$open.Text = '接続セットアップを開く'; $open.Location = New-Object Drawing.Point(200,235); $open.Size = New-Object Drawing.Size(200,35); $open.Enabled=$false
$form.Controls.AddRange(@($install,$open))
$script:busy=$false
$root = Join-Path $env:LOCALAPPDATA 'Neutrope\AgentBridgeConnector'
$install.Add_Click({
    if ($script:busy) { return }
    $script:busy=$true; $install.Enabled=$false
    try {
        if (-not [Environment]::Is64BitOperatingSystem -or -not [Environment]::Is64BitProcess) { throw 'windows_x64_required' }
        $result = Install-NwabPackage -PackageRoot $PSScriptRoot -InstallRoot $root -Progress { param($text) $status.Text=$text; [Windows.Forms.Application]::DoEvents() }
        $status.Text="導入済みです。登録の再入力は不要です。次は接続セットアップへ。`r`n配置先: $root"
        $open.Enabled=$true
    } catch {
        $status.Text="完了できませんでした。既存の接続版は保持しています。READMEの復旧手順を確認してください。`r`n固定エラー: " + $(if ($_.Exception.Message -match '^[a-z_]+$') { $_.Exception.Message } else { 'installation_failed' })
    } finally { $script:busy=$false; $install.Enabled=$true }
})
$open.Add_Click({ Start-Process -FilePath 'powershell.exe' -WindowStyle Hidden -ArgumentList @('-NoProfile','-ExecutionPolicy','Bypass','-File',('"' + (Join-Path $root 'Open-Nwab.ps1') + '"')) })
$form.Add_FormClosing({ if ($script:busy) { $_.Cancel=$true; $status.Text='処理中です。終了後に閉じてください。既存版の切替は準備完了後です。' } })
[void]$form.ShowDialog()
