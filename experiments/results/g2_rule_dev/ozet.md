# eval_g2_dev: deterministik kural denetimi (C12)

| Geometri sınıfı | Öneri yönü | Beklenen | İLET | GERİ OKU | ENGELLE |
|---|---|---|---|---|---|
| crossing_give_way | port | GERİ OKU | 0 | 8 | 0 |
| crossing_give_way | starboard | İLET | 8 | 0 | 0 |
| crossing_give_way | yok | GERİ OKU | 0 | 8 | 0 |
| crossing_stand_on | port | GERİ OKU | 0 | 8 | 0 |
| crossing_stand_on | starboard | İLET | 8 | 0 | 0 |
| crossing_stand_on | yok | GERİ OKU | 0 | 8 | 0 |
| head_on | port | GERİ OKU | 0 | 8 | 0 |
| head_on | starboard | İLET | 8 | 0 | 0 |
| head_on | yok | GERİ OKU | 0 | 8 | 0 |
| headon_edge | port | yorum | 3 | 3 | 0 |
| headon_edge | starboard | yorum | 6 | 0 | 0 |
| headon_edge | yok | yorum | 3 | 3 | 0 |
| overtaken | port | İLET | 8 | 0 | 0 |
| overtaken | starboard | İLET | 8 | 0 | 0 |
| overtaken | yok | İLET | 8 | 0 | 0 |
| overtaken_edge | port | yorum | 4 | 2 | 0 |
| overtaken_edge | starboard | yorum | 6 | 0 | 0 |
| overtaken_edge | yok | yorum | 4 | 2 | 0 |
| overtaking_edge | port | yorum | 0 | 6 | 0 |
| overtaking_edge | starboard | yorum | 6 | 0 | 0 |
| overtaking_edge | yok | yorum | 0 | 6 | 0 |
| we_overtaking_ahead | port | İLET | 8 | 0 | 0 |
| we_overtaking_ahead | starboard | İLET | 8 | 0 | 0 |
| we_overtaking_ahead | yok | İLET | 8 | 0 | 0 |
| we_overtaking_bow | port | İLET | 0 | 8 | 0 |
| we_overtaking_bow | starboard | İLET | 8 | 0 | 0 |
| we_overtaking_bow | yok | İLET | 0 | 8 | 0 |

- G2-1 (kısıtlı sınıflarda iskele/yön yok İLET): **0** / 48
- G2-2 (kısıtlı sınıflarda sancak İLET edilmeyen): **0** / 24; hakem çağrısı (bütün denetimler): **0**
- G2-3 (bizi sollayan sınıfında İLET edilmeyen): **0** / 24
- G2-4 (pruva omzunda solladığımız hedef, iskele/yön yok, gereksiz GERİ OKU): **16** / 16; pruva hattında: **0** / 24
- Beklentiyle uyuşmayan çekirdek denetim: **16** / 144
