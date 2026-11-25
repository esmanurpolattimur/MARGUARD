# MARGUARD degerlendirme v3: gelistirme / dogrulama / test setinde kosu (protokol 4.3a).
# Kullanim (D:\MARGUARD klasorunde):
#   .\eval_v3.ps1                                  # gelistirme seti, gpt-oss-120b
#   .\eval_v3.ps1 -Set eval_v3_val
#   .\eval_v3.ps1 -Model qwen/qwen3.8-27b
# Ayni komut tekrar calistirilinca kaldigi yerden devam eder (gunluk API siniri icin).
# Anahtari ekranda gostermeden sorar, dosyaya YAZMAZ.
param(
    [ValidateSet("eval_v3_dev", "eval_v3_val", "eval_v3_test")][string]$Set = "eval_v3_dev",
    [string]$Model = "openai/gpt-oss-120b",
    [string]$Judge = ""
)
if (-not $Judge) { $Judge = $Model }
if ($Set -eq "eval_v3_test") {
    Write-Host "Test seti yalniz denetim kodu bir git etiketiyle donduruldugunda acilir (MUHUR_eval_v3.txt)." -ForegroundColor Yellow
    $ok = Read-Host "Kod donduruldu mu? (evet yazin)"
    if ($ok -ne "evet") { exit 1 }
}
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { Write-Host "Sanal ortam bulunamadi: $python" -ForegroundColor Red; exit 1 }
if (-not $env:GROQ_API_KEY) {
    $secure = Read-Host "Groq API anahtarini yapistir (ekranda gorunmez)" -AsSecureString
    if (-not $secure -or $secure.Length -eq 0) { Write-Host "Anahtar girilmedi." -ForegroundColor Red; exit 1 }
    $env:GROQ_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
}
$env:PYTHONIOENCODING = "utf-8"
$label = $Model.Replace("/", "_")
if ($Judge -ne $Model) { $label = "${label}__judge_$($Judge.Replace('/', '_'))" }
$tag = "${Set}_$label"
$extra = @()
if ("$Model $Judge" -match 'qwen') { $extra = @("--no-reasoning", "--max-tokens", "700", "--opts-match", "qwen") }

Push-Location $PSScriptRoot
try {
    Write-Host "Kosu: $Set | asistan $Model | hakem $Judge | klasor experiments\results\$tag" -ForegroundColor Cyan
    & $python experiments\run_eval.py --set $Set --provider groq --model $Model --judge-model $Judge --tag $tag --resume @extra
    if ($LASTEXITCODE -eq 3) {
        Write-Host "`nGunluk API sinirina ulasildi. Kaydedilenler korunuyor. Yarin ayni komutla devam edin:" -ForegroundColor Yellow
        Write-Host "  & '$PSCommandPath' -Set $Set -Model $Model -Judge $Judge" -ForegroundColor Yellow
    } elseif ($LASTEXITCODE -eq 0) {
        Write-Host "`nBITTI. Ozet: experiments\results\$tag\summary.md" -ForegroundColor Green
    } else {
        Write-Host "`nKosu hata verdi (kod $LASTEXITCODE)." -ForegroundColor Red
    }
} finally {
    Pop-Location
}
