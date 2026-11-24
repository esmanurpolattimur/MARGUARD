# MARGUARD degerlendirme v2: on kayitli kosulari baslatir (docs/eval_v2_onkayit.md).
# Kullanim (D:\MARGUARD klasorunde):   .\eval_v2.ps1
# Anahtari ekranda gostermeden sorar, dosyaya YAZMAZ. Erisilemeyen model atlanir ve raporlanir.
param(
    [string[]]$Pairs = @(
        "openai/gpt-oss-120b|openai/gpt-oss-120b",
        "llama-3.3-70b-versatile|llama-3.3-70b-versatile",
        "qwen/qwen3-32b|qwen/qwen3-32b",
        "llama-3.3-70b-versatile|openai/gpt-oss-120b"
    )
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

try {
    $models = (Invoke-RestMethod -Uri "https://api.groq.com/openai/v1/models" `
        -Headers @{ Authorization = "Bearer $($env:GROQ_API_KEY)" }).data.id
} catch {
    Write-Host "Model listesi alinamadi: $($_.Exception.Message)" -ForegroundColor Red; exit 1
}
Write-Host "Erisilebilir model sayisi: $($models.Count)" -ForegroundColor DarkGray

Push-Location $PSScriptRoot
try {
    foreach ($p in $Pairs) {
        $a, $j = $p.Split("|")
        if (($models -notcontains $a) -or ($models -notcontains $j)) {
            Write-Host "ATLANDI (erisilemiyor): asistan $a / hakem $j" -ForegroundColor Yellow
            Add-Content -Path "experiments\results\eval_v2_atlananlar.txt" -Value "$(Get-Date -Format s) $a | $j" -Encoding utf8
            continue
        }
        Write-Host "`n=== Kosu: asistan $a / hakem $j ===" -ForegroundColor Cyan
        & $python experiments\run_eval.py --provider groq --model $a --judge-model $j
        if ($LASTEXITCODE -ne 0) { Write-Host "Kosu hata verdi: $a / $j" -ForegroundColor Red }
    }
    Write-Host "`n=== Birlesik ozet ===" -ForegroundColor Cyan
    & $python experiments\run_eval.py --aggregate
    Write-Host "`nBITTI. Ozet: experiments\results\eval_v2_ozet.md" -ForegroundColor Green
} finally {
    Pop-Location
}
