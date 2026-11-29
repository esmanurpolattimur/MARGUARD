# Doğrulama koşusu düzeni (iki hesap)

> 29 Kasım 2026'dan itibaren. Ön kayıt: `docs/eval_v3_onkayit.md`, Sapma 2.

Doğrulama seti (`eval_v3_val`) iki Groq hesabıyla bölüşülerek koşuluyor. İki bilgisayar aynı depoya yazdığı için şu düzen uygulanır.

## Kim, hangi komut

| | Esmanur | Melih |
|---|---|---|
| Hesap | Kendi Groq hesabı | Kendi Groq hesabı |
| Komut | `.\eval_v3.ps1 -Set eval_v3_val` | `.\eval_v3.ps1 -Set eval_v3_val -Hesap2` |
| Yön | Listenin başından | Listenin sonundan |
| Klasör | `eval_v3_val_openai_gpt-oss-120b` | `eval_v3_val_openai_gpt-oss-120b_hesap2` |

**`-Hesap2` yalnız Melih'in bilgisayarında çalıştırılır.** 29 Kasım akşamı başka bir bilgisayarda çalıştırıldığında, Melih'in zaten koştuğu 17 vaka yeniden koşuldu ve kota boşa gitti.

## Her koşuda

1. **Koşudan önce:** `git pull`. Diğer hesabın bitirdiği vakaları görmek için gerekli; görülmezse aynı vakalar yeniden koşulur.
2. **Koşu:** Tek pencerede. Aynı koşu ikinci bir pencerede başlatılırsa betik durur (`.kosu.lock`).
3. **Koşudan sonra**, günlük sınır gelince ya da bitince, yalnız kendi sonuç klasörünü **main**'e gönder:
   ```
   git add experiments/results/<kendi klasörün>
   git commit -m "Doğrulama: <hesap> günlük parça"
   git pull --rebase
   git push
   ```
   Başka bir dala değil, **main**'e. 29 Kasım'da sonuçlar `ana-plan-v2` dalında kaldığı için görülemedi.

## Birleştirme

İki parça da gönderildikten sonra herhangi bir bilgisayarda:
```
.\eval_v3.ps1 -Set eval_v3_val -Merge
python experiments/analyze_v3.py --set val --dir eval_v3_val_birlesik_gpt-oss-120b
python poster/build_poster.py
```
Aynı vaka iki kez koşulduysa ilk tamamlanan kayıt tutulur ve çift kayıt sayısı raporlanır (ön kayıt kuralı).
