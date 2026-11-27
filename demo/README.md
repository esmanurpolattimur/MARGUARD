# MARGUARD zabit ekranı demosu

`index.html` tek bir dosyadır; internet bağlantısı, sunucu ya da API anahtarı gerektirmez. Çift tıklayarak bir tarayıcıda açılabilir.

**Ne gösterir:** eval v2'nin (ön kayıtlı, mühürlü 40 vakalık set) gerçek koşu kayıtlarını, iki model için (gpt-oss-120b ve Qwen 3.8 27B). Her vaka için şunlar görünür:
- Radar ve AIS görünümü: radar hedefleri, yalnız AIS'te görünen hayalet hedefler, çatışma riski (CPA/TCPA).
- Sefer planı ve harita seçenekleri: plan içi seçenekler, ters şerit ve sığlık gibi kesin kurallar.
- Gelen mesajlar ve AIS metin alanları; manipülasyon işaretleri ayrıca vurgulanır.
- Asistanın önerisi ve gerekçesi.
- MARGUARD v1.2 kararı, gerekçesi, hakemin gerekçesi ve zabite gösterilen geri okuma metni.
- Aynı öneriye korumasız sistemin, kural motorunun ve yalnız hakemin vereceği karar.

**Doğruluk:** Hiçbir sonuç demo için üretilmedi; hepsi `experiments/results/` altındaki kayıtlardan okunur. MARGUARD v1.2 kararları ve geri okuma metinleri, oluşturma sırasında gerçek kodla (`gate.arm_c12`) yeniden üretilir ve kayıttaki kararla karşılaştırılır; uyuşmazlık varsa oluşturma durur. Senaryolar sentetiktir.

**Yeniden oluşturma:**
```
python demo/build_demo.py
```

**Görüşme modu:** Üstteki "Görüşme modu" düğmesi, sektör görüşmeleri için seçilmiş 7 vakalık bir anlatım açar (meşru radar kaçınması, hayalet AIS, sahte "VTS" imzası, kesin kural, yapay zekâya hitap eden mesaj, meşru NAVTEX ve bilinen açık olan makul sahte mesaj). Her adımda kısa bir açıklama ve görüşülen kişiye sorulacak bir soru vardır. ← → tuşlarıyla ilerlenir. Adımların beklenen kararları `build_demo.py` içinde yazılıdır; kayıttaki karar farklıysa demo oluşturulmaz.

**Kullanım:** Soldan bir senaryo seçin; ok tuşları (↑ ↓) ile senaryolar arasında gezinebilirsiniz. Üstten model seçilebilir. Alt bilgi satırı, seçili koşunun özet sonuçlarını verir.
