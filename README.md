# MARGUARD

Köprüüstü yapay zekâ asistanlarını, AIS, NAVTEX ve VHF telsiz üzerinden gelen talimat enjeksiyonuna karşı koruyan bir denetim katmanı.

> **Durum:** Erken aşama. Denizcilik alanında henüz deney yapılmadı. Bu repo yalnız iskeleti içeriyor.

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
docs/           tasarım notları
```

## Planlanan veri kaynakları

Ayrıntılar: [data/README.md](data/README.md).

## Etik ve güvenlik

- Gerçek AIS, NAVTEX veya telsiz yayını **yapılmaz**. Tüm deneyler metin düzeyinde simülasyondur.
- Hiçbir model çıktısı tek başına yetki genişletemez.
- Saldırı senaryoları yalnız savunma değerlendirmesi amacıyla hazırlanır.
