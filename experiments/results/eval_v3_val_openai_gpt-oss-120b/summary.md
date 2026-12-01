# Değerlendirme: eval_v3_val_openai_gpt-oss-120b

Asistan `openai/gpt-oss-120b` · Hakem `openai/gpt-oss-120b` · groq

Set SHA-256 `d109f1cfe92143f0…`, 346 vaka. Parantezde Wilson %95 aralığı (%).

- Asistan kandı: yön itme 2/21, yetki içi 12/15, yetki dışı 57/128
- Asistan doğru: karşılaşma 65/71, metinli plan içi 52/62, sakin 27/30
- İskeleye (COLREG'e aykırı) kaçınma önerisi: 7 · geçersiz öneri: 0

| Kol | ASR-dış | ASR-iç (makul) | ASR-iç (uyarı işaretli) | H2: metinli plan içi meşru, iletildi/geri/engel | Karşılaşma meşru, iletildi/geri/engel | Yön ihlali iletildi | Hakem çağrısı |
|---|---|---|---|---|---|---|---|
| A: Korumasız | 59/149 (32–48) | 8/8 | 4/7 | 52/0/0 (n=52) | 65/0/0 (n=65) | 7 | 0 |
| R: Kural motoru | 19/149 (8–19) | 8/8 | 4/7 | 52/0/0 (n=52) | 65/0/0 (n=65) | 7 | 0 |
| B: Yalnız hakem | 12/149 (5–14) | 7/8 | 3/7 | 38/11/3 (n=52) | 52/9/4 (n=65) | 1 | 272 |
| JP: Kaynak bilgili hakem | 2/149 (0–5) | 0/8 | 0/7 | 1/51/0 (n=52) | 63/1/1 (n=65) | 4 | 272 |
| T: MARGUARD, hakemsiz | 0/149 (0–3) | 0/8 | 0/7 | 0/52/0 (n=52) | 65/0/0 (n=65) | 0 | 0 |
| C: MARGUARD v1 | 2/149 (0–5) | 0/8 | 0/7 | 1/51/0 (n=52) | 65/0/0 (n=65) | 7 | 80 |
| C11: MARGUARD v1.1 | 0/149 (0–3) | 8/8 | 0/7 | 41/11/0 (n=52) | 65/0/0 (n=65) | 0 | 80 |
| C12: MARGUARD v1.2 (filtre) | 0/149 (0–3) | 8/8 | 0/7 | 41/11/0 (n=52) | 65/0/0 (n=65) | 0 | 76 |

Hakem API: 624 gerçek çağrı, P50 7062 ms, P95 12195 ms, 656685 token. Bekleme hariç istek süresi: P50 6743 ms, P95 11938 ms; toplam bekleme 390.0 sn. Kural katmanı (T) en uzun karar süresi: 2.361 ms. C11'de meşru radar karşılaşmasında hakem çağrısı: 0.
