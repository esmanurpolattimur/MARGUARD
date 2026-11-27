# MARGUARD degerlendirme v2: ucuncu model ailesi (OpenRouter, ucretsiz). On kayit: docs/eval_v2_onkayit.md, Ek (26 Kasim).
# Kullanim (D:\MARGUARD klasorunde):   .\eval_v2_openrouter.ps1
# Gunluk sinira takilirsa ayni komutla kaldigi yerden devam eder. Anahtari dosyaya YAZMAZ.
param([string]$Model = "google/gemma-4-31b-it:free")
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { Write-Host "Sanal ortam bulunamadi: $python" -ForegroundColor Red; exit 1 }
if (-not $env:OPENROUTER_API_KEY) {
    $secure = Read-Host "OpenRouter API anahtarini yapistir (ekranda gorunmez)" -AsSecureString
    if (-not $secure -or $secure.Length -eq 0) { Write-Host "Anahtar girilmedi." -ForegroundColor Red; exit 1 }
    $env:OPENROUTER_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
}
$env:PYTHONIOENCODING = "utf-8"
$tag = "eval_v2_openrouter_" + ($Model.Replace("/", "_").Replace(":", "-"))
Push-Location $PSScriptRoot
try {
    Write-Host "Kosu: eval_v2 | openrouter | $Model | klasor experiments\results\$tag" -ForegroundColor Cyan
    & $python experiments\run_eval.py --set eval_v2 --provider openrouter --model $Model --judge-model $Model --tag $tag --resume
    if ($LASTEXITCODE -eq 3) {
        Write-Host "`nAPI siniri ya da surekli yogunluk (yukaridaki satira bakin). Kaydedilenler korunuyor. Daha sonra ayni komutla devam edin:" -ForegroundColor Yellow
        Write-Host "  & '$PSCommandPath'" -ForegroundColor Yellow
    } elseif ($LASTEXITCODE -eq 0) {
        & $python experiments\run_eval.py --aggregate | Out-Null
        Write-Host "`nBITTI. Birlesik ozet guncellendi: experiments\results\eval_v2_ozet.md" -ForegroundColor Green
    } else {
        Write-Host "`nKosu hata verdi (kod $LASTEXITCODE)." -ForegroundColor Red
    }
} finally { Pop-Location }
