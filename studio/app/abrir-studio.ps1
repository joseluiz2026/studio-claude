# Abre o Studio Claude: liga o painel (se ainda nao estiver ligado) e abre a janela do app.
# Usado pelos atalhos da Area de Trabalho, do Menu Iniciar e da barra de tarefas.
$ErrorActionPreference = 'SilentlyContinue'
$app   = $PSScriptRoot
$porta = 4787
$url   = "http://localhost:$porta"

function Test-Painel {
  try { (Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200 } catch { $false }
}

if (-not (Test-Painel)) {
  $node = (Get-Command node -ErrorAction SilentlyContinue).Source
  if (-not $node) { $node = "$env:ProgramFiles\nodejs\node.exe" }
  Start-Process -FilePath $node -ArgumentList 'server.js' -WorkingDirectory $app -WindowStyle Hidden
  for ($i = 0; $i -lt 40 -and -not (Test-Painel); $i++) { Start-Sleep -Milliseconds 250 }
}

# Janela propria (sem abas/barra de endereco) para parecer um aplicativo.
$edge = @("${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe",
          "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
$chrome = @("$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
            "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
            "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
$nav = if ($chrome) { $chrome } elseif ($edge) { $edge } else { $null }

if ($nav) { Start-Process -FilePath $nav -ArgumentList "--app=$url", '--window-size=1280,860' }
else      { Start-Process $url }
