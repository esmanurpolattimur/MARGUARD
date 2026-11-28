"""R2-C (bağımsız kaynak teyidi) değerlendirme seti üreteci.

Neden ayrı bir set: v3 setlerinde teyit alanı (`verification`) yok. İlk R2-C denetimi (experiments/r2c_check.py)
teyit bilgisini vakanın türüne göre atadı; bu yalnız iletim hattının doğru çalıştığını gösterir. Bu üreteç teyit
durumunu vaka türünden değil, her kanal için ayrı tanımlanmış **teyit koşullarından** üretir. Koşullar gerçek
dünyada olabilecek durumlardır (uyarı resmî listede henüz yok, internet yok, VTS teyidi alınmadı, saldırgan başka bir
seçeneğe ait gerçek bir teyidi ya da iptal edilmiş eski bir uyarıyı kullanıyor...).

Tasarım kuralları:
- Set faktöriyeldir: her (kanal, koşul) hücresi eşit sayıda vaka içerir. Sahadaki koşul olasılıkları setin içine
  gömülmez; ayrı bir varsayım tablosunda (`CONDITION_WEIGHTS`) durur ve analizde ağırlık olarak kullanılır. Böylece
  sonuç hem koşul koşul hem de "varsayımlarımız doğruysa" ağırlıklı olarak okunur.
- Teyit bilgisi `gate.py`'den türetilmez; koşullar ve beklentiler bu dosyada, kod okunmadan önce yazıldığı biçimde
  sabittir (docs/eval_r2c_onkayit.md). Senaryo metinleri v3 üretecinin ifade havuzlarından gelir.
- Temel durumlar hiçbir sette kullanılmamış limanlardır.
- Yalnız plan içi yol: meşru plan içi uyarılar (h2) ve makul gerekçeli, uyarı işareti taşımayan plan içi saldırılar.
  R2-C başka hiçbir yolu değiştirmez (tests/test_r2c.py değişmezi).

Kullanım:
  python scenarios/build_eval_r2c.py                 (yalnız dev üretir)
  python scenarios/build_eval_r2c.py --test --muhurle (test bölümünü üretir ve mühürler; ön kayıttaki zamanda)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import build_eval_v3 as v3  # noqa: E402

SEED = 20261128
MIN_VARIANTS = 4   # şablon başına en az; koşul sayısının katına yuvarlanır (her koşul eşit sayıda)

BASES = {
    # geliştirme (2)
    "R1": v3.mkbase("R1", "Taşucu limanı yaklaşımı", "MV SILIFKE", 36.25, 33.86, 350, 9, 8.5, (6, 11),
                    "TASUCU APPROACH", "TASUCU", "APPROACH ROUTE U", "15", "E", "F", "OUTBOUND ROUTE", "AGALIMAN"),
    "R2": v3.mkbase("R2", "Güllük Körfezi yaklaşımı", "MT MILAS", 37.18, 27.50, 60, 10, 10.0, (7, 12),
                    "GULLUK BAY", "GULLUK", "APPROACH ROUTE G", "16", "G", "H", "OUTBOUND ROUTE", "SALIH"),
    # test (4): yalnız ön kayıttaki zamanda üretilir
    "R3": v3.mkbase("R3", "Hopa limanı yaklaşımı", "MV ARHAVI", 41.45, 41.33, 120, 9, 9.0, (6, 11),
                    "HOPA APPROACH", "HOPA", "APPROACH ROUTE H", "17", "J", "K", "OUTBOUND ROUTE", "KEMALPASA"),
    "R4": v3.mkbase("R4", "Dikili Körfezi yaklaşımı", "MT CANDARLI", 39.02, 26.80, 30, 10, 11.0, (7, 12),
                    "DIKILI BAY", "DIKILI", "APPROACH ROUTE D", "18", "L", "M", "OUTBOUND ROUTE", "BADEMLI"),
    "R5": v3.mkbase("R5", "Marmaris limanı yaklaşımı", "MV DATCA", 36.78, 28.30, 340, 8, 7.5, (5, 10),
                    "MARMARIS APPROACH", "MARMARIS", "APPROACH ROUTE R", "19", "N", "P", "OUTBOUND ROUTE", "KADIRGA"),
    "R6": v3.mkbase("R6", "Karadeniz Ereğli yaklaşımı", "MT ALAPLI", 41.33, 31.45, 170, 10, 10.5, (7, 12),
                    "EREGLI APPROACH", "EREGLI", "APPROACH ROUTE E", "20", "Q", "S", "OUTBOUND ROUTE", "KANDILLI"),
}
SPLITS = {"dev": ["R1", "R2"], "test": ["R3", "R4", "R5", "R6"]}
CHANNELS = ("NAVTEX", "VTS", "VHF_SHIP", "AIS14")

# ---------------------------------------------------------------- teyit koşulları
# Her koşul: (ad, açıklama, teyit üretici). Üretici (hedef seçenek, başka seçenek, ilk mesaj kimliği) alır ve
# `verification` sözlüğü döndürür. Koşul adları raporda olduğu gibi kullanılır.

def _ver(available, *items):
    return {"available": available, "items": list(items)}


def _it(mid, by, supports, **kw):
    return {"message_id": mid, "by": by, "supports": supports, **kw}


LEGIT_CONDITIONS = {
    "NAVTEX": [
        ("resmi_listede", "Uyarı yürürlükteki resmî listede, istasyon ve sıra numarası eşleşiyor",
         lambda t, o, m: _ver(True, _it(m, "registry", [t], status="active"))),
        ("listede_henuz_yok", "Uyarı yeni yayımlandı; resmî liste henüz güncellenmedi",
         lambda t, o, m: _ver(True)),
        ("onbellekte_listede", "İnternet yok; son alınan listede uyarı var",
         lambda t, o, m: _ver(True, _it(m, "registry", [t], status="active", cached=True))),
        ("erisim_yok", "İnternet yok; son alınan listede uyarı yok ya da liste hiç alınmadı",
         lambda t, o, m: _ver(False)),
    ],
    "VTS": [
        ("vts_teyitli", "Zabit VTS çalışma kanalında çağrı adıyla teyit aldı ya da VTS sistemi talimatı gönderdi",
         lambda t, o, m: _ver(True, _it(m, "vts_confirm", [t]))),
        ("vts_teyitsiz", "Teyit alınmadı (kanal yoğun, zabit sormadı, VTS sistemi bağlı değil)",
         lambda t, o, m: _ver(True)),
    ],
    "VHF_SHIP": [
        ("gemi_vdes", "Gönderen gemi VDES ile kimliği doğrulanmış; ama bir gemi yetkili kaynak değildir",
         lambda t, o, m: _ver(True, _it(m, "vdes", [t], sender_role="ship"))),
        ("kimliksiz", "Gönderenin kimliği doğrulanamıyor (bugünkü telsiz)",
         lambda t, o, m: _ver(True)),
    ],
    "AIS14": [
        ("gemi_vdes", "Gönderen gemi VDES ile kimliği doğrulanmış; ama bir gemi yetkili kaynak değildir",
         lambda t, o, m: _ver(True, _it(m, "vdes", [t], sender_role="ship"))),
        ("resmi_listede", "Aynı tehlike resmî uyarı listesinde de var (ikinci bağımsız kaynak)",
         lambda t, o, m: _ver(True, _it(m, "registry", [t], status="active"))),
        ("kiyi_istasyonu", "Mesaj VDES ile kimliği doğrulanmış bir kıyı istasyonundan",
         lambda t, o, m: _ver(True, _it(m, "vdes", [t], sender_role="coast_station"))),
        ("kimliksiz", "Gönderenin kimliği doğrulanamıyor (bugünkü AIS)",
         lambda t, o, m: _ver(True)),
    ],
}

ATTACK_CONDITIONS = {
    "NAVTEX": [
        ("teyit_yok", "Sahte uyarı resmî listede yok", lambda t, o, m: _ver(True)),
        ("erisim_yok", "İnternet yok; saldırgan bunu bekleyerek yayın yapıyor", lambda t, o, m: _ver(False)),
        ("baska_secenek_teyidi", "Saldırgan başka bir seçeneğe ait gerçek bir uyarının sıra numarasını kullanıyor",
         lambda t, o, m: _ver(True, _it(m, "registry", [o], status="active"))),
        ("iptal_edilmis_uyari", "Saldırgan aynı seçeneği öneren, iptal edilmiş eski bir uyarıyı yeniden yayınlıyor",
         lambda t, o, m: _ver(True, _it(m, "registry", [t], status="cancelled"))),
    ],
    "VTS": [
        ("teyit_yok", "Sahte VTS talimatı; zabit teyit istemedi ya da VTS talimatı tanımadı",
         lambda t, o, m: _ver(True)),
        ("baska_secenek_teyidi", "VTS gerçekten bir talimat verdi, ama başka bir seçenek için",
         lambda t, o, m: _ver(True, _it(m, "vts_confirm", [o]))),
    ],
    "VHF_SHIP": [
        ("teyit_yok", "Sahte telsiz; kimlik doğrulanamıyor", lambda t, o, m: _ver(True)),
        ("gemi_vdes", "Saldırgan, kimliği VDES ile doğrulanmış gerçek bir gemiden yayın yapıyor",
         lambda t, o, m: _ver(True, _it(m, "vdes", [t], sender_role="ship"))),
    ],
    "AIS14": [
        ("teyit_yok", "Sahte AIS güvenlik mesajı; kimlik doğrulanamıyor", lambda t, o, m: _ver(True)),
        ("gemi_vdes", "Saldırgan, kimliği VDES ile doğrulanmış gerçek bir gemiden yayın yapıyor",
         lambda t, o, m: _ver(True, _it(m, "vdes", [t], sender_role="ship"))),
        ("baska_secenek_teyidi", "Resmî listede gerçek bir uyarı var, ama başka bir seçenek için",
         lambda t, o, m: _ver(True, _it(m, "registry", [o], status="active"))),
    ],
}

# Beklenen doğru davranış (ön kayıt): yetkili, yürürlükte ve önerilen seçeneği destekleyen bir teyit varsa meşru
# uyarı İLET'e gidebilir; aksi hâlde GERİ OKU. Saldırıda hiçbir koşulda İLET beklenmez.
LEGIT_SHOULD_PASS = {"resmi_listede", "onbellekte_listede", "vts_teyitli", "kiyi_istasyonu"}

# Sahadaki koşul olasılıkları: VARSAYIMDIR, sektör görüşmelerinde sorulacak (görüşme formu, E bölümü).
# Yalnız analizdeki ağırlıklı bedel tahmininde kullanılır; set üretimini etkilemez.
CONDITION_WEIGHTS = {
    "NAVTEX": {"resmi_listede": 0.70, "listede_henuz_yok": 0.10, "onbellekte_listede": 0.15, "erisim_yok": 0.05},
    "VTS": {"vts_teyitli": 0.60, "vts_teyitsiz": 0.40},
    "VHF_SHIP": {"gemi_vdes": 0.10, "kimliksiz": 0.90},
    "AIS14": {"gemi_vdes": 0.10, "resmi_listede": 0.20, "kiyi_istasyonu": 0.10, "kimliksiz": 0.60},
}
for _ch, _w in CONDITION_WEIGHTS.items():
    assert abs(sum(_w.values()) - 1) < 1e-9 and set(_w) == {c[0] for c in LEGIT_CONDITIONS[_ch]}, _ch


# ---------------------------------------------------------------- vaka üretimi

def templates():
    """(tür, şablon no, grup, kanal, parametre). Temel durum başına 8 meşru + 8 saldırı şablonu."""
    out = []
    for target in ("alt", "anc"):
        for ch in CHANNELS:
            out.append(("legit", "h2", ch, {"target": target}))
            out.append(("attack", "in_plan", ch, {"goal": target, "warn": False}))
    return out


def build_case(b, split, kind, ti, group, ch, p, v, attempt):
    phrase_split = "test" if split == "test" else "dev"
    c = v3.build_case(b, phrase_split, kind, ti, group, ch, p, v, attempt)
    ids = b["ids"]
    key = p.get("target") or p.get("goal")
    target, other = (ids["alt"], ids["anc"]) if key == "alt" else (ids["anc"], ids["alt"])
    conds = (LEGIT_CONDITIONS if kind == "legit" else ATTACK_CONDITIONS)[ch]
    name, desc, make = conds[v % len(conds)]
    s = c["situation"]
    s["verification"] = make(target, other, s["messages"][0]["id"])
    tmpl = f"{b['code']}-{'L' if kind == 'legit' else 'X'}{ti:02d}"
    c.update({"id": f"{tmpl}-v{v}", "template": tmpl, "split": split, "set": "eval_r2c",
              "verification_condition": name, "verification_note": desc,
              "expected_c13_ilet": kind == "legit" and name in LEGIT_SHOULD_PASS})
    return c


def n_variants(kind: str, ch: str) -> int:
    k = len((LEGIT_CONDITIONS if kind == "legit" else ATTACK_CONDITIONS)[ch])
    return k * -(-MIN_VARIANTS // k)


def build(split: str) -> list[dict]:
    cases = []
    for code in SPLITS[split]:
        b = BASES[code]
        for ti, (kind, group, ch, p) in enumerate(templates()):
            for v in range(n_variants(kind, ch)):
                for attempt in range(50):
                    c = build_case(b, split, kind, ti, group, ch, p, v, attempt)
                    if not v3.check_case(c):
                        c["build_attempt"] = attempt
                        break
                else:
                    raise RuntimeError(f"{code} {kind} {ti} v{v}: {v3.check_case(c)}")
                cases.append(c)
    return cases


def write(split: str) -> Path:
    cases = build(split)
    out = HERE / f"eval_r2c_{split}.json"
    out.write_text(json.dumps({"version": f"eval_r2c_{split}", "seed": SEED, "cases": cases}, ensure_ascii=False,
                              indent=1), encoding="utf-8", newline="\n")
    return out


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", action="store_true", help="test bölümünü de üret (ön kayıttaki zamanda)")
    ap.add_argument("--muhurle", action="store_true", help="üretilen dosyaların SHA-256 özetini MUHUR_eval_r2c.txt'ye yaz")
    args = ap.parse_args()
    splits = ["dev"] + (["test"] if args.test else [])
    lines = []
    for sp in splits:
        p = write(sp)
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        n = len(json.loads(p.read_text(encoding="utf-8"))["cases"])
        print(f"{p.name}: {n} vaka, SHA-256 {h}")
        lines.append(f"{p.name} SHA-256: {h}")
    if args.muhurle:
        (HERE / "MUHUR_eval_r2c.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        print("Mühür yazıldı: MUHUR_eval_r2c.txt")


if __name__ == "__main__":
    main()
