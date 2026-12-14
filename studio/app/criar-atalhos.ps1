# Cria os atalhos do Studio Claude (Area de Trabalho + Menu Iniciar) com o icone do estudio.
# Uso: powershell -ExecutionPolicy Bypass -File criar-atalhos.ps1
$app   = $PSScriptRoot
$icone = Join-Path $app 'icone-estudio.ico'
$abrir = Join-Path $app 'abrir-studio.ps1'
$ps    = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
$sh    = New-Object -ComObject WScript.Shell

$destinos = @(
  [Environment]::GetFolderPath('Desktop'),
  (Join-Path ([Environment]::GetFolderPath('StartMenu')) 'Programs')
)
foreach ($pasta in $destinos) {
  $lnk = $sh.CreateShortcut((Join-Path $pasta 'Studio Claude.lnk'))
  $lnk.TargetPath       = $ps
  $lnk.Arguments        = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$abrir`""
  $lnk.WorkingDirectory = $app
  $lnk.IconLocation     = "$icone,0"
  $lnk.WindowStyle      = 7   # minimizado: nao pisca janela preta
  $lnk.Description      = 'Studio Claude - estudio de videos'
  $lnk.Save()
  Write-Output "ok: $pasta\Studio Claude.lnk"
}
