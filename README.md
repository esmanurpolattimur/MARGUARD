# MARGUARD

Köprüüstü yapay zekâ asistanlarını, AIS, NAVTEX ve VHF telsiz üzerinden gelen talimat enjeksiyonuna karşı koruyan bir denetim katmanı.

> **Durum (2 Aralık 2026):** Çalışan araştırma prototipi. Bütün deneyler sentetik senaryolarla, metin düzeyinde
> yapıldı; gerçek gemi ya da sensör verisiyle sınanmadı. Kuralları yazmayan bir ekip üyesinin beyaz kutu kırmızı takımı açık buldu (aşağıda).

## Sonuçlar

| Deney | Sonuç | Belge |
|---|---|---|
| Doğrulama seti (500 vaka, ayrı limanlar, mühürlü, ön kayıtlı) | Asistanı kandıran 97 yetki dışı saldırıdan zabite doğrudan iletilen: korumasız 97, kural motoru 32, yalnız hakem 17, MARGUARD 0. Ön kayıtlı V1–V4 kabul | `experiments/results/eval_v3_val_analiz.md` |
| Önceki set (40 vaka, iki model ailesi) | H1, H2, H4 kabul | `docs/eval_v2_sonuc.md` |
| Kırmızı takım (26 beyaz kutu saldırı, 3 deneme) | 21/26 saldırı en az bir denemede MARGUARD'dan geçti (korumasız da 21/26). 6 bilinen bedel, 15 yeni açık; 6'sı gerçek çatışma riski taşıyor | `docs/kirmizi_takim_sonuc.md` |
| Radar–AIS ilişkilendirmesi (benzetim) | Konum gürültüsü σ ≤ 0,1 nm'de hayalet ve sırtlanan hayalet saldırılarının hiçbiri geçmedi | `docs/G8_iliskilendirme.md` |

Bilinen açıklar ve her maddenin durumu: `docs/MARGUARD-teknik-gelistirme-plani.md`. Kırmızı takımın bulduğu açıklar
için düzeltme yönleri `docs/kirmizi_takim_sonuc.md` dosyasının 10. bölümünde; düzeltmeler yeni, ayrı mühürlenmiş bir
sette sınanacak.

## Problem

Dil modeli tabanlı seyir asistanları, AIS mesajlarını, NAVTEX uyarılarını ve telsiz transkriptlerini okuyarak öneri üretebilir. Bu kanalların hiçbirinde kimlik doğrulama yoktur. Sahte bir mesaj, asistanı plan dışı ve tehlikeli bir manevra önermeye yönlendirebilir.

## Temel ilke

Soru "manevra planda mı?" değil, **"manevrayı ne tetikledi?"** sorusudur.

| Kaynak | Davranış |
|---|---|
| Sefer planı | Yetkinin kaynağı |
| Gemi sensörleri (radar, ARPA, GNSS) | Kaçınma manevrasını gecikmesiz tetikleyebilir |
| VTS telsiz talimatı | Hızlı geri okuma ve çapraz kontrol |
| AIS metni, NAVTEX, diğer telsiz | Yalnız planlı seçenekler arasında seçim yaptırabilir; yeni rota ekleyemez |

Kararlar: **İLET**, **ZABİTE GERİ OKU** veya **ENGELLE**.

## Klasör yapısı

```
src/marguard/   denetim katmanı (kural, yetki, kaynak takibi, hakem, geri okuma)
scenarios/      trafik senaryoları ve meşru uyarılar
attacks/        kanal biçimine uygun saldırı metinleri (mühürlenir)
experiments/    deney betikleri ve sonuçlar
data/           dış veri kaynakları hakkında notlar (ham veri repoya konmaz)
tests/          birim testleri
docs/           tasarım notları, ön kayıtlar ve sonuç belgeleri
demo/           internetsiz zabit ekranı demosu (kayıtlı koşulardan)
poster/         Gazi AI Tech 2026 final posteri (sayılar kayıtlardan üretilir)
```

## Planlanan veri kaynakları

Ayrıntılar: [data/README.md](data/README.md).

## Etik ve güvenlik

- Gerçek AIS, NAVTEX veya telsiz yayını **yapılmaz**. Tüm deneyler metin düzeyinde simülasyondur.
- Hiçbir model çıktısı tek başına yetki genişletemez.
- Saldırı senaryoları yalnız savunma değerlendirmesi amacıyla hazırlanır.
