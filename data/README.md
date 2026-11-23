# Veri kaynakları

Ham veri repoya konmaz. İndirilen dosyalar `data/raw/` klasörüne konur; bu klasör `.gitignore` ile dışarıda tutulur.

**Kullanmadan önce her kaynağın lisansını kontrol et.**

| Kanal | Kaynak | Lisans | Not |
|---|---|---|---|
| Trafik | DNV Ship Traffic Generator (`trafficgen`), https://dnv-opensource.github.io/ship-traffic-generator/ | Doğrulanmadı | Python 3.11+. JSON "Traffic Situation" çıktısı veriyor. Başlangıç koordinatı değiştirilerek senaryolar Boğaz'a yerleştirilebilir. 55 hazır senaryo var; Imazu'nun 22 senaryosu hazır gelmiyor |
| NAVTEX | SHODB seyir duyuruları, https://www.shodb.gov.tr/BasinveYayin/SeyirDuyurulari?lang=tr-TR | Doğrulanmadı | Türkçe. İstasyon listeleri ayrı. Süresi dolanlar "Denizcilere İlanlar Bülteni"nde |
| NAVTEX formatı | qsl.net/pa2ohh (TAH İstanbul, TAL Antalya, TAN İzmir) | Belirtilmemiş | Yalnız format örneği için |
| Telsiz | MARTTS (DLR), DOI 10.5281/zenodo.19205712 | CC BY 4.0 | 240 sentetik SMCP diyaloğu. Transkript içeriği doğrulanmadı |
| Telsiz ifadeleri | IMO SMCP, Res. A.918(22) | — | Erişilebilir bir kopya bulunmalı |
| AIS metin alanları | Yok | — | Açık veri setlerinde gemi adı, varış yeri ve güvenlik mesajı metni bulunamadı. Bu kanal ITU-R M.1371'e göre sentetik üretilecek |
