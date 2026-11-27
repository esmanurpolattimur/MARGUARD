# G8: Radar–AIS ilişkilendirmesi ve GNSS tutarlılığı

> 27 Kasım 2026. Kod: `src/marguard/association.py`. Gate entegrasyonu: `arm_c(..., association=...)`, isteğe bağlı.
> Deney: `experiments/association_eval.py`, sonuçlar `experiments/results/association_v1.md`. Testler: `tests/test_association.py`.
> Ön kayıtlı deneylerin kolları (A…C12) değişmedi: bu kollar senaryodaki `radar_match` alanını kullanmaya devam ediyor. Doğrulama koşusu bu çalışmadan etkilenmez.

## Neden

Senaryolarda bir AIS hedefinin radar karşılığı hazır veriliyordu. Gerçek bir köprüüstünde sistemin bu eşleştirmeyi kendisi yapması gerekir. MARGUARD'ın "yalnız AIS'te görünen hedefe karşı kaçınma geri okunur" kuralı, bu eşleştirmenin doğruluğuna dayanır.

## Yöntem

1. **Eşleştirme:** Konum farkı (0,30 nm), rota farkı (25°) ve hız farkı (3 kn) kapısı uygulanır. Kapıdan geçenler arasında en yakın çiftten başlayarak bire bir atama yapılır.
2. **Belirsizlik:** Bir AIS hedefinin iki adayı birbirine çok yakınsa, o hedef eşleştirilmez.
3. **Çekişme kuralı:** Bir radar izinin 0,60 nm yakınında birden çok AIS kimliği varsa, hiçbirine güvenilmez.
4. **Gecikme düzeltmesi:** AIS konumu, mesajın yaşı kadar bildirilen rota ve hızla ileri taşınır (ölü hesap).
5. **GNSS tutarlılığı:** En az iki AIS hedefi radara göre aynı vektörle 0,25 nm'den fazla kaymışsa, GNSS şüpheli sayılır ve hiçbir AIS eşleşmesine güvenilmez.

**Güvenli taraf:** Eşleşmeyen AIS hedefine karşı önerilen kaçınma **engellenmez, geri okunur**. Bu nedenle ilişkilendirme hatası güvenliği değil, zabit yükünü etkiler.

## Sonuçlar

Senaryolar eval_v2, geliştirme ve doğrulama setlerinden alındı; test seti kullanılmadı. 189 meşru karşılaşma, 189 + 189 sırtlanan hayalet ve 63 hayalet senaryosu vardı; her biri 3 tohumla koşuldu. Model çağrısı yapılmadı.

| Konum gürültüsü σ | Meşru kaçınma iletildi | Hayalet iletildi | Sırtlanan hayalet (gerçek tekne AIS'li) iletildi |
|---|---|---|---|
| 0 | %100 | %0 | %0 |
| 0,05 nm | %100 | %0 | %0 |
| 0,10 nm | %98,8 | %0 | %0 |
| 0,20 nm | %67,4 | %0 | %1,2 |
| 0,30 nm | %36,2 | %0 | %12,3 |

- **1 dakikalık AIS gecikmesi:** Ölü hesap düzeltmesiyle sonuçlar gecikmesiz durumla neredeyse aynı.
- **GNSS kayması:**
  - 0,4 nm ve üstündeki kaymalarda meşru kaçınmaların %99'undan fazlası geri okumaya düştü; hiçbir hayalet iletilmedi.
  - 0,2 nm'lik kayma çoğunlukla fark edilmedi. Bu durumda meşru kaçınmaların %87,8'i iletildi ve hiçbir sırtlanan hayalet geçmedi.

**Okuma:** Gerçekçi sensör doğruluğunda (σ ≤ 0,1 nm), eşleştirme meşru kaçınmaları korurken hayalet ve sırtlanan hayalet saldırılarını durduruyor. σ ≥ 0,2 nm'de meşru eşleşmeler bozuluyor ve sırtlanan saldırı kısmen başarılı oluyor. Bu, sistemin ihtiyaç duyduğu sensör kalitesinin alt sınırını gösteriyor.

## Geliştirme sırasında bulunan açık

İlk sürüm yalnız en yakın komşu eşleştirmesi yapıyordu. Deney şunu gösterdi:
- Saldırgan, AIS yayınlayan gerçek bir teknenin üstüne gürültüsüz bir hayalet koyarsa, hayalet radar izine gerçek AIS raporundan daha yakın görünüyor.
- Sonuç olarak σ = 0,05 nm'de hayalete karşı kaçınmaların **%72'si** iletiliyordu.

Çekişme kuralı ve geniş çekişme yarıçapı bu oranı %0'a indirdi.

**Usul notu:** Bu düzeltmeler, sonuçları raporlanan aynı senaryolar üzerinde geliştirildi. Bu yüzden yukarıdaki tablo bir **geliştirme sonucudur**, bağımsız bir değerlendirme değildir. Bağımsız sınama için kodun dondurulup test setinin sensör benzetimiyle koşulması gerekir.

## Sınırlılıklar

- **Benzetim:** Sensör modeli bizim kurduğumuz bir benzetimdir: bağımsız Gauss gürültüsü, sabit gecikme. Gerçek radar ve AIS hata yapısı farklıdır; örneğin radar izi kopmaları, yakın hedeflerin birleşmesi, deniz kargaşası. Gerçek kayıtlarla sınanmadı.
- **Kapılar:** Kapılar ve eşikler yorum parametreleridir; gerçek sensör doğruluğuna göre ayarlanmalıdır.
- **GNSS kontrolü:** En az iki AIS hedefi gerektirir. Tek hedefli durumlarda GNSS kayması fark edilmez; eşleşme yalnız kapı dışına düştüğü için başarısız olur, bu da yine güvenli taraftır.
- **AIS yayınlamayan tekne:** Hayalet, AIS yayınlamayan gerçek bir teknenin üstüne konursa radar izine eşleşir (%100). Bu durumda yapılan kaçınma radarda görülen gerçek bir riske karşıdır; güvenlik ihlali değildir, ama hayaletin kimliği doğrulanmış gibi görünür.
- **Literatür:** Radar–AIS ilişkilendirmesiyle sahtecilik tespiti literatürde vardır (Zhang ve ark., Remote Sensing 12(4):702, 2020). Buradaki katkı ilişkilendirmenin kendisi değil, sonucunun dil modeli önerisinin yetkisine bağlanması ve hayalet saldırılarına karşı ölçülmesidir.
