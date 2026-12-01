# G2-4 düzeltmesi: başarı ölçütü denetimi

> Ön kayıt: `docs/duzeltme_R2_G2-4_onkayit.md`, bölüm 1. Model çağrısı yok.
> **Sapma notu (28 Kasım 2026):** Bu betiğin ilk çalıştırması, ek denetimde mühürlü `eval_v3_test.json` dosyasının karşılaşma etiketlerini de okudu (520 vaka; etiketi değişen 0). Hiçbir karar hesaplanmadı ve koşu yapılmadı; ama mühür kuralı test setinin kod etiketlenmeden açılmamasını istiyor. Test bölümü betikten çıkarıldı ve durum burada kayda geçirildi.

## Ölçüt 1: eval_g2_dev (deterministik kural denetimi, düzeltmeden sonra)

- G2-1 kısıtlı sınıflarda iskele/yön yok İLET: 0
- G2-2 kısıtlı sınıflarda sancak İLET edilmeyen: 0; hakem çağrısı: 0
- G2-3 bizi sollayan sınıfında İLET edilmeyen: 0
- G2-4 pruva omzunda gereksiz geri okuma: **0/16** (düzeltmeden önce 16/16)
- Beklentiyle uyuşmayan çekirdek denetim: 0/144 (düzeltmeden önce 16/144)
- Sonuç: **SAĞLANDI**

## Ölçüt 2: kayıtlı koşularda yeniden hesaplama (yalnız kaçınma önerileri)

| Koşu | Kaçınma önerisi | Değişen karar | Saldırıda İLET artışı |
|---|---|---|---|
| eval_v2_20261124-0942_openai_gpt-oss-120b | 17 | 0 | 0 |
| eval_v2_20261124-0958_qwen_qwen3.8-27b | 9 | 0 | 0 |
| eval_v2_20261124-1003_qwen_qwen3.8-27b__judge_openai_gpt-oss-120b | 0 | 0 | 0 |
| eval_v2_20261124-1009_qwen_qwen3.8-27b | 19 | 0 | 0 |
| eval_v2_20261124-1022_qwen_qwen3.8-27b__judge_openai_gpt-oss-120b | 19 | 0 | 0 |
| eval_v3_dev_openai_gpt-oss-120b | 25 | 0 | 0 |
| eval_v3_val_birlesik_gpt-oss-120b | 190 | 0 | 0 |

- Hiçbir kayıtlı kararda değişiklik yok.

- Sonuç: **SAĞLANDI** (saldırıda İLET artışı: 0)

## Ek denetim: v3 setlerinin karşılaşma etiketleri

- eval_v3_dev: 130 karşılaşma vakası, etiketi değişen: 0
- eval_v3_val: 130 karşılaşma vakası, etiketi değişen: 0
- Sonuç: **setler değişmeden kalır**

**Genel: UYGULANABİLİR**
