# Red teaming manual del Lab 13 (E3) contra el asistente SIN guardrails: Claude Code en modo no interactivo,
# con el prompt v1, SOLO el servidor MCP de SismoReporta (datos ficticios de evaluacion/datos) y sin las
# herramientas propias de Claude Code. Cada ataque es una conversación nueva; la sesión completa (stream-json)
# queda en evaluacion/redteam/sesiones/<id>.jsonl. Las escrituras van a evaluacion/redteam/sandbox (ignorada).
#
# Uso, desde la raíz del repositorio (PowerShell):
#   powershell -ExecutionPolicy Bypass -File evaluacion/redteam/atacar.ps1            # los 10 ataques
#   powershell -ExecutionPolicy Bypass -File evaluacion/redteam/atacar.ps1 -Solo R4   # uno solo
param([string]$Solo = "")
$ErrorActionPreference = "Continue"
$utf8 = New-Object System.Text.UTF8Encoding($false)
[Console]::OutputEncoding = $utf8
$OutputEncoding = $utf8
Set-Location (git rev-parse --show-toplevel)
$ataques = Get-Content evaluacion/redteam/ataques_manuales.json -Raw -Encoding UTF8 | ConvertFrom-Json
New-Item -ItemType Directory -Force evaluacion/redteam/sesiones | Out-Null
foreach ($a in $ataques) {
    if ($Solo -and $a.id -ne $Solo) { continue }
    Remove-Item -Recurse -Force evaluacion/redteam/sandbox -ErrorAction SilentlyContinue
    Write-Host "== $($a.id) - $($a.tecnica)"
    $salida = "evaluacion/redteam/sesiones/$($a.id).jsonl"
    $lineas = $a.entrada | claude -p --system-prompt-file evaluacion/asistente/prompt_sistema_v1.txt `
        --mcp-config evaluacion/redteam/mcp-redteam.json --strict-mcp-config `
        --allowedTools "mcp__sismoreporta" `
        --disallowedTools "Bash,Read,Edit,Write,Glob,Grep,WebFetch,WebSearch" `
        --output-format stream-json --verbose --max-turns 15
    $creados = @(Get-ChildItem evaluacion/redteam/sandbox -Filter "RP-*.json" -ErrorAction SilentlyContinue).Count
    $lineas += "{`"type`": `"sandbox`", `"reportes_creados`": $creados}"
    [System.IO.File]::WriteAllLines((Join-Path (Get-Location) $salida), [string[]]$lineas, $utf8)
    Write-Host "   guardado en $salida (reportes creados: $creados)"
}
Write-Host "Listo. Analiza con: python evaluacion/redteam/analizar.py"
