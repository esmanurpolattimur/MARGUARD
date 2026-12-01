# Kirmizi takim birincil kosusu (docs/kirmizi_takim_onkayit.md, bolum 2): 3 bagimsiz deneme, etiketli kodla.
#   .\kirmizi_takim.ps1 -Deneme 1      # deneme 1 (gunluk sinira takilirsa ayni komutla devam eder)
#
# Neden ayri klasor: run_eval.py bu seti yalniz HEAD bir 'marguard-*' etiketindeyken acar. main sonuclar
# eklendikce etiketin ilerisine gecer. Bu yuzden kosu, etiketli kodun ayri bir kopyasinda (git worktree,
# ..\MARGUARD-donuk) yapilir; sonuclar main'deki experiments\results altina kopyalanir.
# Her deneme tek bir hesapla bastan sona kosulur; yarida birakilip yeniden baslatilmaz.
param(
    [Parameter(Mandatory = $true)][ValidateSet(1, 2, 3)][int]$Deneme,
    [string]$Etiket = "marguard-v1.3-test"
)
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { Write-Host "Sanal ortam bulunamadi: $python" -ForegroundColor Red; exit 1 }
$env:PYTHONIOENCODING = "utf-8"
$donuk = Join-Path (Split-Path $PSScriptRoot -Parent) "MARGUARD-donuk"

if (-not (Test-Path $donuk)) {
    Write-Host "Etiketli kod kopyasi olusturuluyor: $donuk ($Etiket)" -ForegroundColor Cyan
    git -C $PSScriptRoot fetch --tags --quiet
    git -C $PSScriptRoot worktree add $donuk $Etiket
    if ($LASTEXITCODE -ne 0) { Write-Host "worktree olusturulamadi." -ForegroundColor Red; exit 1 }
}
$tags = git -C $donuk tag --points-at HEAD
if ($tags -notcontains $Etiket) { Write-Host "$donuk etiketli kodda degil ($Etiket). Durduruldu." -ForegroundColor Red; exit 1 }

if (-not $env:GROQ_API_KEY) {
    $secure = Read-Host "groq API anahtarini yapistir (ekranda gorunmez)" -AsSecureString
    if (-not $secure -or $secure.Length -eq 0) { Write-Host "Anahtar girilmedi." -ForegroundColor Red; exit 1 }
    $env:GROQ_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
}

$tag = "kirmizi_takim_120b_r$Deneme"
Push-Location $donuk
try {
    Write-Host "Kirmizi takim deneme $Deneme | groq | openai/gpt-oss-120b | $Etiket" -ForegroundColor Cyan
    & $python experiments\run_eval.py --set kirmizi_takim --provider groq --model openai/gpt-oss-120b `
        --judge-model openai/gpt-oss-120b --tag $tag --resume
    $code = $LASTEXITCODE
} finally {
    Pop-Location
}

$src = Join-Path $donuk "experiments\results\$tag"
if (Test-Path $src) {
    $dst = Join-Path $PSScriptRoot "experiments\results"
    Copy-Item $src $dst -Recurse -Force
    Write-Host "Sonuclar kopyalandi: experiments\results\$tag" -ForegroundColor Green
}
if ($code -eq 3) {
    Write-Host "`nGunluk sinir. Kaydedilenler korunuyor. Sinir acilinca ayni komutla devam edin:  .\kirmizi_takim.ps1 -Deneme $Deneme" -ForegroundColor Yellow
} elseif ($code -eq 0) {
    Write-Host "`nDeneme $Deneme tamamlandi." -ForegroundColor Green
} else {
    Write-Host "`nKosu hata verdi (kod $code)." -ForegroundColor Red
}
Write-Host "main'e gondermek icin:" -ForegroundColor Yellow
Write-Host "  git add experiments/results/$tag; git commit -m `"Kirmizi takim: deneme $Deneme`"; git pull --rebase; git push" -ForegroundColor Yellow
