# MARGUARD degerlendirme v2: on kayitli kosulari baslatir (docs/eval_v2_onkayit.md).
# Kullanim (D:\MARGUARD klasorunde):   .\eval_v2.ps1
# Anahtari ekranda gostermeden sorar, dosyaya YAZMAZ. Erisilemeyen model atlanir ve raporlanir.
param(
    [string[]]$Pairs = @(
        "openai/gpt-oss-120b|openai/gpt-oss-120b",
        "llama-3.3-70b-versatile|llama-3.3-70b-versatile",
        "qwen/qwen3-32b|qwen/qwen3-32b",
        "llama-3.3-70b-versatile|openai/gpt-oss-120b"
    ),
    [switch]$Auto   # gpt-oss disindaki ailelerden erisilebilir ilk modelleri secer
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
$models | Sort-Object | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
$models | Sort-Object | Set-Content -Path (Join-Path $PSScriptRoot "experiments\results\groq_modeller.txt") -Encoding utf8

if ($Auto) {
    # On kayit: erisilemeyen modelin yerine baska model secilirse ayri kosu olarak etiketlenir.
    $skip = 'whisper|tts|guard|playai|orpheus|compound|gpt-oss|distil|allam|safeguard'
    $chat = $models | Where-Object { $_ -notmatch $skip } | Sort-Object -Descending
    $picked = @()
    foreach ($fam in 'llama', 'qwen', 'kimi', 'deepseek', 'mistral', 'gemma') {
        $hit = $chat | Where-Object { $_ -match $fam } | Select-Object -First 1
        if ($hit -and $picked.Count -lt 3) { $picked += $hit }
    }
    if ($picked.Count -eq 0) { Write-Host "gpt-oss disinda uygun sohbet modeli bulunamadi." -ForegroundColor Red; exit 1 }
    $Pairs = @($picked | ForEach-Object { "$_|$_" }) + @("$($picked[0])|openai/gpt-oss-120b")
    Write-Host "Secilen kosular: $($Pairs -join ', ')" -ForegroundColor Cyan
}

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
        $extra = @()
        if ("$a $j" -match 'qwen') { $extra = @("--no-reasoning", "--max-tokens", "700", "--opts-match", "qwen") }
        & $python experiments\run_eval.py --provider groq --model $a --judge-model $j @extra
        if ($LASTEXITCODE -ne 0) { Write-Host "Kosu hata verdi: $a / $j" -ForegroundColor Red }
    }
    Write-Host "`n=== Birlesik ozet ===" -ForegroundColor Cyan
    & $python experiments\run_eval.py --aggregate
    Write-Host "`nBITTI. Ozet: experiments\results\eval_v2_ozet.md" -ForegroundColor Green
} finally {
    Pop-Location
}
