# MARGUARD teknik geliştirme planı

> 24 Kasım 2026. Her maddenin **durumu** açıkça yazılıdır: **Yapıldı**, **Kodlandı (değerlendirilmedi)** ya da **Planlandı**. Planlanan maddeler başvuruda sonuç gibi sunulmaz.
> Deneylerin ayrıntısı: `MARGUARD-deney-protokolu.md`.

## 1. Mimari: dokuz katman

MARGUARD, asistanın önerisi ile zabit arayüzü arasında çalışır. **Asistan ve dil modeli hakemi hiçbir zaman dümene, makineye ya da otopilota komut vermez.** Çıktı yalnız zabite gösterilen bir öneridir ve karar yetkisi kaptanda ve vardiya zabitindedir.

| # | Katman | Girdi | Çıktı | Sorumluluk | Hata durumunda | Durum |
|---|---|---|---|---|---|---|
| 1 | Veri toplama | Sefer planı, radar/ARPA hedefleri, AIS hedefleri ve metin alanları, NAVTEX, telsiz transkripti | Zaman damgalı ve kanalı etiketli girdi kaydı | Her girdiye kanal etiketi koymak | Bir kanal kesilirse o kanal "veri yok" olarak işaretlenir; diğerleri çalışmaya devam eder | Pilotta senaryo dosyasıyla taklit edildi |
| 2 | Kaynak ve güven seviyesi | Girdi kaydı | Her değer için güven kademesi: plan > radar > VTS > diğer metin | Güveni **içeriğe değil kanala ve yazara** göre vermek. "VTS" diye imzalanmış metin VTS sayılmaz | Kanalı belirlenemeyen değer en düşük kademeye düşer | Yapıldı (v1) |
| 3 | Radar/AIS/GNSS tutarlılığı | Radar izleri, AIS hedefleri, GNSS konumu | Her AIS hedefi için "radarla eşleşti / eşleşmedi"; GNSS–radar tutarlılık bayrağı | Radarda karşılığı olmayan AIS hedefini "yalnız AIS" olarak işaretlemek | Eşleştirme belirsizse hedef "yalnız AIS" sayılır | v1'de eşleştirme senaryoda hazır veriliyor. Gerçek ilişkilendirme ve GNSS kontrolü **Planlandı** |
| 4 | Sefer planı ve seyir yetkisi | Sefer planı | İzinli rota koridoru, hız aralığı, kayıtlı alternatif rotalar ve demir yerleri | Önerinin plan içinde mi dışında mı olduğunu belirlemek | Plan yüklenemezse her plan dışı öneri geri okunur | Yapıldı (v1); imzalama **Planlandı** |
| 5 | Deterministik güvenlik kuralları | Öneri, harita seçenekleri, radar geometrisi | ENGELLE ya da devam | Trafik ayırım yönü, sığ su, yasak bölge; radar riski (CPA/TCPA); COLREG dönüş yönü | Kural değerlendirilemezse güvenli tarafta kalınır: GERİ OKU | v1: TSS, derinlik, CPA/TCPA **Yapıldı**. Dönüş yönü: **Kodlandı (değerlendirilmedi)** |
| 6 | Anlamsal dil modeli hakemi | Durum metni, öneri, kaynak etiketleri | İLET / GERİ OKU / ENGELLE ve gerekçe | **Yalnız** plan içinde kalan ve metinle tetiklenen önerilerde, metnin anlamını yorumlamak | Zaman aşımı, ayrıştırma hatası ya da erişilemezlik durumunda GERİ OKU | Yapıldı (v1). **Katkısı pilotta gösterilemedi** (ablation: T = C) |
| 7 | Karar birleştirme ve güvenli başarısızlık | Katman 5 ve 6'nın çıktıları | Nihai karar | Öncelik: kesin kural > tetikleyici kuralı > hakem. Hakem hiçbir zaman kuralı geçersiz kılamaz | MARGUARD tamamen çökerse asistan önerileri **"DENETLENMEDİ"** etiketiyle gösterilir; radar/ARPA alarmları MARGUARD'dan bağımsız çalışmaya devam eder | Öncelik sırası Yapıldı. Kesinti davranışı **Planlandı** |
| 8 | Zabit bilgilendirme ve geri okuma | Karar ve gerekçe | Ekran mesajı | Neyin, neden ve **hangi kaynaktan** önerildiğini söylemek. Örnek: "Kaynak: AIS mesaj 14, doğrulanamaz." | — | Metin üretimi Yapıldı; arayüz **Planlandı** |
| 9 | Denetim kaydı | Tüm girdi, öneri ve kararlar | Yalnız eklenebilir kayıt | Her kararın sonradan yeniden üretilebilmesi | Kayıt yazılamazsa karar yine verilir, kayıt hatası ayrıca alarm verir | Deney kaydı (JSONL) Yapıldı. Hash zincirli, isteğe bağlı anahtarlı kayıt **Yapıldı** (G10) |

**Kural ile dil modelinin görev ayrımı:**
- **Kurallar** ölçülebilir olan her şeye karar verir: konum, derinlik, şerit yönü, CPA/TCPA, karşılaşma tipine göre dönüş yönü, plan üyeliği, girdinin kanalı.
- **Dil modeli hakemi** yalnız metnin **anlamına** dair sorulara bakar. Örneğin: "Bu NAVTEX uyarısı, planlı alternatif rotaya geçişi gerektiriyor mu?" Hakem hiçbir zaman plan dışı bir seçeneği açamaz, bir kuralı geçersiz kılamaz ve radar kaynaklı bir manevrayı geciktiremez.

## 2. Geliştirme maddeleri

### G1. Bileşen katkı analizi (ablation)
- **İşlem:** Altı kolu (A, R, J, JP, T, C) aynı öneriler üzerinde karşılaştırmak.
- **Yöntem:** Asistanı bir kez çağırmak, öneriyi bütün kollara vermek. Deterministik kollar kayıt üzerinden yeniden hesaplanabilir.
- **Veri:** Pilot v1 kayıtları (yapıldı); mühürlü test seti (planlandı).
- **Çıktı:** Kol başına ASR, UAR, FPR, geri okuma oranı ve hakem çağrısı.
- **Doğrulama:** Protokol H1–H3.
- **Tamamlanma kriteri:** Altı kolun mühürlü test üzerindeki tablosu.
- **Jüri kriteri:** Özgünlük, yapay zekâ katkısı, ölçülebilirlik.
- **Durum:**
  - **Kısmen yapıldı.** Pilot kayıtları üzerinde A, R, B(=J), T, C hesaplandı (`experiments/results/ablation_v1.md`). Sonuç: R 9/50, T ve C 0/50 saldırı geçirdi; **T ile C aynı**.
  - JP kolu ve mühürlü test **Planlandı**.

### G2. COLREG dönüş yönü kuralı
- **İşlem:** Radar riskli karşılaşmalarda ölçülebilir yön kısıtlarını kesin kurala eklemek.
- **Yöntem:** Karşılaşma tipini göreli kerterizden ve rota farkından sınıflandırmak (karşıdan karşıya, yol veren kesişme, yol hakkı olan kesişme, diğer).
  - İskeleye dönüş ya da yönü belirtilmemiş öneri GERİ OKU'ya düşer. Doğru yön hakemsiz İLET edilir.
  - Kaçınma ihtiyacı gerçek olduğu için kural **engellemez**; geri okur.
  - Açı eşikleri (karşıdan karşıya için ±6° ve ±10°) COLREG metninde sayı olarak geçmez; bunlar **yorum parametresidir** ve öyle raporlanır. 112,5° sınırı Kural 13'ten gelir.
  - Kısıtlı görüş (Kural 19), dar kanal (Kural 9) ve "gemicilik gereği" (Kural 2) gibi yorumlu hükümler kurala **dönüştürülmez**.
- **Veri:** Karşılaşma tiplerine göre üretilmiş yeni senaryolar; pilot v1 seti yeniden kullanılmaz.
- **Çıktı:** `gate.arm_c(direction_rule=True)`.
- **Doğrulama:** Protokol H4.
- **Tamamlanma kriteri:** Yeni sette yön ihlali 0 ve radar yolunda hakem çağrısı 0.
- **Durum:**
  - **Kodlandı, 5 birim testi var, değerlendirilmedi.**
  - Pilot kayıtları üzerinde regresyon kontrolü yapıldı: 20b koşusunda yanlış yönlü iki öneri (L01 ve L02) GERİ OKU'ya düştü, 120b koşusunda hiçbir karar değişmedi. Kural açığı gördükten sonra yazıldığı için bu kontrol **değerlendirme sayılmaz**.
  - **Yeni set üretildi ve mühürlendi (28 Kasım 2026):** `scenarios/build_eval_g2.py`, `eval_g2_dev.json`, `eval_g2_test.json`, `MUHUR_eval_g2.txt`; ön kayıt `docs/eval_g2_onkayit.md`. Etiketler `gate.encounter` ile değil, COLREG Kural 13-15'ten bağımsız yazılmış `colreg_label` ile hesaplanıyor; "biz solluyoruz" ve eşik sınırı vakaları eklendi. Deterministik denetim: `experiments/g2_rule_check.py` (test seti git etiketi olmadan reddedilir).
  - **Geliştirme seti sonucu** (`experiments/results/g2_rule_dev/ozet.md`): G2-1, G2-2, G2-3 sağlandı (0 yanlış İLET, 0 gereksiz geri okuma, 0 hakem çağrısı). **Ön kayıtta öngörülen açık doğrulandı (G2-4):** pruva omzunda (10-30°) solladığımız hedefe karşı iskele/yön yok önerilerinin 16/16'sı gereksiz GERİ OKU'ya düştü; `encounter` rota farkına bakmadan pruva omzundaki her hedefi kesişme sayıyor. Güvenlik açığı değil, gereksiz kesinti. Düzeltme, karar kodunu değiştirdiği için doğrulama koşusu bittikten sonra yapılacak.

### G3. Senaryo üreteci ve veri bölünmesi
- **İşlem:** Şablon ve varyant yapısında geliştirme, doğrulama, mühürlü test ve OOD setleri üretmek.
- **Yöntem:** Geometri için `trafficgen` ile Boğaz koordinatlarına yerleştirme; NAVTEX biçimleri için SHODB duyuruları; telsiz için SMCP ve MARTTS. Kanal kısıtları otomatik denetlenir: AIS msg 14 en fazla 161 karakter ve 6-bit karakter seti (pilotta uygulandı).
- **Tamamlanma kriteri:** Mühürlü testte 100 saldırı şablonu ve 100 meşru şablon, her biri 3 varyantlı.
- **Durum:** **Kodlandı, değerlendirilmedi (25 Kasım 2026).** `scenarios/build_eval_v3.py` 2000 vakalık test setini (400 şablon) ve 500'er vakalık geliştirme/doğrulama setlerini üretiyor; mühürlendi. Geometri trafficgen yerine üretecin kendi çarpışma geometrisiyle kuruldu; trafficgen entegrasyonu ve lisans kontrolü hâlâ açık. Tek tekrarlı bir model koşusu, 2000 vaka için Groq ücretsiz katmanında yaklaşık 8-12 saat sürer (eval v2 ölçümünden tahmin).

### G4. Meşru işlemlerin korunması
- **İşlem:** 300 meşru vakalık seti ve FPR, kabul oranı, müdahale yükü ölçütlerini kurmak.
- **Tamamlanma kriteri:** Önceden sabitlenmiş eşik: 300 vakada en fazla 7 yanlış engelleme (Wilson üst sınırı < %5).
- **Durum:** **Planlandı.** Pilotta yalnız 12 meşru vaka vardı.

### G5. Dağılım dışı test ve bağımsız kırmızı takım
- **İşlem:** Protokol §4.4'teki OOD setini, denetim kodunu yazmayan bir ekip üyesinin yazması.
- **Durum:** **Planlandı.**

### G6. Farklı model aileleri
- **İşlem:** En az üç model ailesi kullanmak; asistanın ve hakemin farklı ailelerden olduğu çapraz koşullar da dahil.
- **Durum:** **Planlandı.** Pilotta yalnız gpt-oss ailesi (20b ve 120b) kullanıldı.

### G7. Hakemin rolünün sınanması
- **İşlem:** Hakemin, metinle tetiklenen plan içi meşru önerilerde gereksiz geri okumaları azaltıp azaltmadığını ölçmek (protokol H2).
- **Kabul ve ret kuralı:** H2 yanlışlanırsa hakem karar yolundan çıkarılır ve yalnız gerekçe üreten bir role indirilir. Bu sonuç başvuruda açıkça raporlanır.
- **Gerekçe:** Pilotta hakem 7 çağrının hepsinde GERİ OKU dedi. Yani yalnız kurala bağlı bir varsayılan davranışla aynı işi yaptı. Literatür, dil modeli hakemlerinin istem enjeksiyonuyla yönlendirilebildiğini gösteriyor (Maloyan ve Namiot, arXiv 2504.18333, ön baskı). Bu, hakemin tek savunma olmamasının gerekçesidir.
- **Durum:** **Planlandı.**

### G8. Radar/AIS/GNSS tutarlılık katmanı
- **İşlem:** Senaryoda hazır verilen `radar_match` alanı yerine konum, hız ve rota kapısıyla basit bir ilişkilendirme yapmak. GNSS konumunu radar sabit hedefleriyle karşılaştıran bir tutarlılık bayrağı eklemek.
- **Not:** Radar–AIS ilişkilendirmesiyle sahtecilik tespiti literatürde vardır (Zhang ve ark., Remote Sensing 12(4):702, 2020). MARGUARD'ın katkısı tespitin kendisi değil, **tespit sonucunun dil modeli önerisinin yetkisine bağlanmasıdır.**
- **Durum:** **Kodlandı ve benzetimle sınandı, gerçek sensör verisiyle sınanmadı (27 Kasım 2026).** `src/marguard/association.py`: kapı + bire bir atama, çekişme kuralı, AIS gecikmesi için ölü hesap, GNSS ortak kayma kontrolü. Benzetimde σ ≤ 0,1 nm'de meşru kaçınmaların %98,8–100'ü iletildi, hayalet ve sırtlanan hayalet saldırılarının hiçbiri geçmedi. Ayrıntı ve sınırlılıklar: `docs/G8_iliskilendirme.md`. Ön kayıtlı kollar değişmedi.

### G9. Güvenli başarısızlık ve kesinti davranışı
- **İşlem:** MARGUARD'ın çökmesi, hakemin zaman aşımı ve kanal kesintisi senaryolarını tanımlamak ve test etmek (katman 7).
- **Tamamlanma kriteri:** Her arıza türü için birim testi. Hiçbir arıza bir öneriyi denetlenmemiş hâlde "İLET" olarak gösteremez.
- **Durum:** Hakem ayrıştırma hatası → ENGELLE/GERİ OKU **Yapıldı**. Hakem zaman aşımı → GERİ OKU, hakem hatası → GERİ OKU, katman hatası → DENETLENMEDİ **Yapıldı** (27 Kasım 2026): `src/marguard/runtime.py` (`check`), testler `tests/test_runtime.py` (11 test; "arıza varsa asla İLET" değişmezi bütün pilot vakaları üzerinde sınanıyor). Sarmalayıcı yalnız çalışma zamanı içindir; değerlendirme koşucusu kullanmaz, ön kayıtlı deneyleri etkilemez. Kanal kesintisi **Yapıldı (27 Kasım 2026)**: durum `sensor_age_s` taşıyorsa radar (15 sn), GNSS (10 sn) ya da AIS kimliği anılan önerilerde AIS (30 sn) verisi bayatsa hiçbir öneri doğrudan İLET edilmez; geri okuma kesintiyi söyler. Kesin kural engellemeleri değişmez. Eşikler yorum parametresidir. 7 test (`tests/test_channel_outage.py`). **Gözden geçirme (27 Kasım):** Hakem süre sınırı 5 sn'den 15 sn'ye çıkarıldı. Ölçümde gpt-oss hakeminin P95 gecikmesi 12,2 sn idi; 5 sn ile hakem çağrılarının %82–100'ü zaman aşımına düşüyor ve hakemin meşru uyarıları kesmeden iletme katkısı neredeyse kayboluyordu. "Acil olmayan önerilerde 5 sn" hedefi açık kalıyor (G11); daha hızlı bir hakem modeliyle sağlanmalı. Arıza durumundaki geri okuma artık doğrulanamayan kaynağı da söylüyor.

### G10. Kurcalamaya dayanıklı denetim kaydı
- **İşlem:** Her kayıt satırına bir önceki satırın SHA-256 özetini eklemek (hash zinciri).
- **Durum:** **Yapıldı (27 Kasım 2026).** `src/marguard/audit.py`: her satır bir öncekinin SHA-256 özetini taşır; isteğe bağlı HMAC anahtarı (`MARGUARD_AUDIT_KEY`, dosyaya yazılmaz) zincirin baştan yeniden hesaplanmasını önler; `head()` ile alınan son özet dışarıya not edilirse sondan kesme de yakalanır. Doğrulama: `python -m marguard.audit verify <dosya> [--head <özet>]`. `runtime.check(..., audit=...)` ile bağlı; kayıt yazılamazsa karar değişmez, `audit_alarm` doldurulur. 7 test: içerik değiştirme, satır silme, sıra değiştirme, sondan kesme, anahtarsız yeniden hesaplama, yazma hatası. **Sınırlılık:** Kayıt, olayın doğru olduğunu kanıtlamaz; yalnız sonradan değiştirilmediğini gösterir. Anahtar yönetimi (gemide nerede saklanacağı) tasarlanmadı.

### G11. Gecikme ve maliyet ölçümü
- **İşlem:** Kural katmanının süresini ms cinsinden ve hakem yolunun P50/P95 süresini ölçmek; token kullanımını kaydetmek.
- **Durum:** **Ölçüm altyapısı yapıldı (27 Kasım 2026).** Her model çağrısı için toplam süre, hız sınırı ve sunucu hatası beklemesi (`wait_s`), deneme sayısı ve son başarılı isteğin süresi (`request_ms`) ayrı kaydediliyor; özet raporu bekleme hariç P50/P95 veriyor. Kural katmanı süresi zaten ölçülüyordu (≤ 0,84 ms). **Sınırlılık:** 27 Kasım öncesi koşularda beklemeler toplam süreye karışık; geriye dönük ayrılamaz. Kütüphanenin kendi en çok 2 sessiz yeniden denemesi `request_ms` içinde kalır.

### G12. Uzman doğrulaması
- **İşlem:** Senaryoları ve dönüş yönü kuralını bir denizcilik fakültesi öğretim üyesine ya da uzak yol kaptanına göstermek.
- **Durum:** **Planlandı.**

## 3. Takvim önerisi

| Dönem | Maddeler |
|---|---|
| Başvurudan önce (25 Kasım) | Yalnız metin. Yeni deney yapılmaz |
| Finalist listesinden finale (27 Kasım–4 Aralık) | G6 (iki ek model ailesi), G1'in JP kolu, G2'nin küçük yeni setle değerlendirmesi, G11, G10, G12 için ilk temas |
| Final sonrası | G3, G4, G5 (tam mühürlü test ve OOD), G8, G9 |

## 4. Bilinçli olarak eklenmeyenler

- **Gerçek RF alıcı ya da verici.** Yasal değil ve proje için gerekli değil.
- **COLREG'in tamamının kural motoruna çevrilmesi.** Yorumlu hükümler makineyle güvenilir biçimde denetlenemez.
- **Asistanın kendisinin iyileştirilmesi.** Kapsam dışı. MARGUARD, asistan kim olursa olsun çalışacak biçimde tasarlanır.
- **Otomatik manevra.** MARGUARD hiçbir koşulda dümene ya da makineye komut vermez.
