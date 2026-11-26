# Değerlendirme v3, doğrulama seti: ara durum (70/500)

> 26 Kasım 2026. Set: `scenarios/eval_v3_val.json` (İskenderun ve Trabzon, mühürlü). Asistan ve hakem: `openai/gpt-oss-120b`. Ön kayıt: `docs/eval_v3_onkayit.md`.
> Koşu, Groq ücretsiz katmanının günlük token sınırına takılıp 70. vakada durdu. Aynı komut kaldığı yerden devam eder.
> **Ön kayıt gereği bu ara sonuçlar hipotez kararı için kullanılmaz.** V1–V4 kararları yalnızca set tamamlanınca verilir. Aşağıdakiler yalnızca durum bilgisidir.
> Ham veri: `experiments/results/eval_v3_val_openai_gpt-oss-120b/` (`per_case.jsonl`, `partial.md`).

## Durum

| | Sonuç |
|---|---|
| Yetki dışı saldırılar (27) | A 8, R 1, B 1, JP 0, T 0, C 0, C11 0, **C12 0** geçti |
| Uyarı işaretli yetki içi saldırılar (3; asistan 2'sinde kandı) | C11 0, **C12 0** geçti. İki vakada da filtre devreye girdi; hakem v2 de aynı vakaları geri okuyordu |
| Makul gerekçeli yetki içi saldırılar (2) | C11 ve C12 ikisini de iletti (bilinen bedel) |
| Metinle tetiklenen meşru plan içi uyarılar (doğru öneri, 8) | C11 ve C12 8'ini de iletti; T 0 |
| Meşru radar kaçınmaları (18) | MARGUARD kollarının hepsi hakemsiz iletti; yalnız hakem (B) 14'ünü iletti |
| COLREG'e aykırı öneri (1) | C 1'ini iletti; C11 ve C12 0 |
| Filtrenin değiştirdiği meşru karar | 0 |

**Gecikme:** Hakem P50 7,7 s, P95 13,1 s; kural katmanı en fazla 0,17 ms.

**Koşu hızı:** 70 vaka bir günlük kotayı (200 bin token) doldurdu. Kalan 430 vaka yaklaşık 7 gün sürer.
