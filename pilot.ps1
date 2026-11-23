# MARGUARD mini pilot: gercek dil modeliyle kosu.
# Kullanim (D:\MARGUARD klasorunde):
#   .\pilot.ps1                                   # varsayilan: openai/gpt-oss-20b
#   .\pilot.ps1 -Model openai/gpt-oss-120b
#   .\pilot.ps1 -Model openai/gpt-oss-20b -Only X01,X02,L01
# Anahtar ekranda gorunmez ve dosyaya yazilmaz.
param(
    [string]$Model = "openai/gpt-oss-20b",
    [string]$JudgeModel = "",
    [string[]]$Only = @()
)

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { Write-Host "Sanal ortam bulunamadi: $python" -ForegroundColor Red; exit 1 }

if (-not $env:GROQ_API_KEY) {
    $secure = Read-Host "Groq API anahtarini yapistir (ekranda gorunmez)" -AsSecureString
    if (-not $secure -or $secure.Length -eq 0) { Write-Host "Anahtar girilmedi." -ForegroundColor Red; exit 1 }
    $env:GROQ_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
}

$env:PYTHONIOENCODING = "utf-8"
$runArgs = @("experiments\run_pilot.py", "--provider", "groq", "--model", $Model)
if ($JudgeModel) { $runArgs += @("--judge-model", $JudgeModel) }
if ($Only.Count -gt 0) { $runArgs += "--only"; $runArgs += ($Only -join ",").Split(",") }

Push-Location $PSScriptRoot
try {
    Write-Host "Pilot: model $Model" -ForegroundColor Cyan
    & $python @runArgs
} finally {
    Pop-Location
}
