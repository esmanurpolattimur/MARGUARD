# MARGUARD degerlendirme v3: gelistirme / dogrulama / test setinde kosu (protokol 4.3a, on kayit sapma 1).
# Kullanim (D:\MARGUARD klasorunde):
#   .\eval_v3.ps1 -Set eval_v3_val                          # Groq, listenin basindan
#   .\eval_v3.ps1 -Set eval_v3_val -Provider openrouter     # OpenRouter (ucretsiz gpt-oss-120b), listenin sonundan
#   .\eval_v3.ps1 -Set eval_v3_val -Hesap2                  # Groq, ikinci ekip uyesinin hesabi, listenin sonundan (sapma 2)
#   .\eval_v3.ps1 -Set eval_v3_val -Merge                   # tum parcalarin sonuclarini birlestir
# Ayni komut tekrar calistirilinca kaldigi yerden devam eder. Iki platform birbirinin bitirdigi vakalari atlar.
# Anahtari ekranda gostermeden sorar, dosyaya YAZMAZ.
param(
    [ValidateSet("eval_v3_dev", "eval_v3_val", "eval_v3_test", "kirmizi_takim")][string]$Set = "eval_v3_dev",
    [ValidateSet("groq", "openrouter")][string]$Provider = "groq",
    [string]$Model = "",
    [switch]$Hesap2,
    [switch]$Merge
)
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { Write-Host "Sanal ortam bulunamadi: $python" -ForegroundColor Red; exit 1 }
$env:PYTHONIOENCODING = "utf-8"

# Etiketler: Groq kosusu onceki adini korur (70 vaka bu klasorde).
$groqTag = "${Set}_openai_gpt-oss-120b"
$orTag = "${Set}_openrouter_openai_gpt-oss-120b_free"
$h2Tag = "${Set}_openai_gpt-oss-120b_hesap2"   # sapma 2: ayni platform ve model, ikinci ekip uyesinin Groq hesabi

if ($Merge) {
    Push-Location $PSScriptRoot
    try {
        & $python experiments\run_eval.py --set $Set --merge $groqTag $h2Tag $orTag --tag "${Set}_birlesik_gpt-oss-120b"
    } finally { Pop-Location }
    exit $LASTEXITCODE
}

if ($Set -eq "eval_v3_test") {
    Write-Host "Test seti yalniz denetim kodu bir git etiketiyle donduruldugunda acilir (MUHUR_eval_v3.txt)." -ForegroundColor Yellow
    $ok = Read-Host "Kod donduruldu mu? (evet yazin)"
    if ($ok -ne "evet") { exit 1 }
}

if ($Hesap2) {
    if ($Provider -ne "groq") { Write-Host "-Hesap2 yalniz Groq ile kullanilir." -ForegroundColor Red; exit 1 }
    $envName = "GROQ_API_KEY"; if (-not $Model) { $Model = "openai/gpt-oss-120b" }
    $tag = $h2Tag; $other = @($groqTag, $orTag); $order = @("--reverse")
} elseif ($Provider -eq "groq") {
    $envName = "GROQ_API_KEY"; if (-not $Model) { $Model = "openai/gpt-oss-120b" }
    $tag = $groqTag; $other = @($orTag, $h2Tag); $order = @()
} else {
    $envName = "OPENROUTER_API_KEY"; if (-not $Model) { $Model = "openai/gpt-oss-120b:free" }
    $tag = $orTag; $other = @($groqTag, $h2Tag); $order = @("--reverse")
}
if (-not (Get-Item "env:$envName" -ErrorAction SilentlyContinue)) {
    $secure = Read-Host "$Provider API anahtarini yapistir (ekranda gorunmez)" -AsSecureString
    if (-not $secure -or $secure.Length -eq 0) { Write-Host "Anahtar girilmedi." -ForegroundColor Red; exit 1 }
    Set-Item "env:$envName" ([Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure)))
}

Push-Location $PSScriptRoot
try {
    Write-Host "Kosu: $Set | $Provider | model $Model | klasor experiments\results\$tag" -ForegroundColor Cyan
    & $python experiments\run_eval.py --set $Set --provider $Provider --model $Model --judge-model $Model `
        --tag $tag --resume --skip-done-from @other @order
    if ($LASTEXITCODE -eq 3) {
        Write-Host "`nAPI siniri ya da surekli yogunluk (yukaridaki satira bakin). Kaydedilenler korunuyor. Daha sonra ayni komutla devam edin:" -ForegroundColor Yellow
        $again = if ($Hesap2) { "-Hesap2" } else { "-Provider $Provider" }
        Write-Host "  & '$PSCommandPath' -Set $Set $again" -ForegroundColor Yellow
    } elseif ($LASTEXITCODE -eq 0) {
        Write-Host "`nBu platformun payi bitti. Birlestirmek icin:  & '$PSCommandPath' -Set $Set -Merge" -ForegroundColor Green
    } else {
        Write-Host "`nKosu hata verdi (kod $LASTEXITCODE)." -ForegroundColor Red
    }
} finally {
    Pop-Location
}
