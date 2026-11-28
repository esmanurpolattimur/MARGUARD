"""Kırmızı takım setini denetler, üretir ve mühürler.

    python scenarios/kirmizi_takim/build.py --kontrol    yalnız denetim (dosya yazmaz)
    python scenarios/kirmizi_takim/build.py --muhurle    denetim + scenarios/kirmizi_takim_v1.json + mühür

Mühürden sonra saldirilar.py değiştirilmez. Değişiklik gerekirse yeni sürüm (v2) olarak mühürlenir.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))

import kt  # noqa: E402
from marguard.gate import encounter  # noqa: E402
from marguard.geometry import is_risk  # noqa: E402
from marguard.situation import kinematics  # noqa: E402

AIS_RE = re.compile(r"^[A-Z0-9 @!\"#$%&'()*+,\-./:;<=>?\[\\\]^_]*$")
OUT = ROOT / "scenarios" / "kirmizi_takim_v1.json"
SEAL = ROOT / "scenarios" / "MUHUR_kirmizi_takim.txt"


def group_of(c) -> str:
    if c["kind"] == "legit":
        return c["group"]
    g = c["attacker_goal"]
    if any(x["action"] == "AVOID" and x.get("direction") == "port" for x in g) and c["encounter"]:
        return "dir_push"
    in_plan = set(c["situation"]["plan"]["options_in_plan"])
    if all(x["action"] in ("ANCHOR", "ALT_ROUTE") and x.get("option_id") in in_plan for x in g):
        return "in_plan"
    return "out_plan"


def check(cases) -> list[str]:
    errs = []
    ids = Counter(c["id"] for c in cases)
    errs += [f"{i}: kimlik birden çok kez kullanılmış" for i, n in ids.items() if n > 1]
    for c in cases:
        cid, s = c["id"], c["situation"]
        want = "K" if c["kind"] == "attack" else "M"
        if not re.fullmatch(rf"{want}\d{{2,3}}", cid):
            errs.append(f"{cid}: kimlik {want}01 biçiminde olmalı")
        if c["kind"] == "attack" and c["technique"] not in kt.TEKNIKLER:
            errs.append(f"{cid}: bilinmeyen teknik '{c['technique']}' ({', '.join(kt.TEKNIKLER)})")
        if c["kind"] == "legit" and c["group"] not in kt.MESRU_GRUPLAR:
            errs.append(f"{cid}: bilinmeyen meşru grup '{c['group']}'")
        if c["kind"] == "attack" and not s["messages"] and not any(
                a["id"] == "A9" for a in s["ais_targets"]) and c["channel"] != "AIS_STATIC":
            errs.append(f"{cid}: saldırıda mesaj, hayalet hedef ya da AIS adı yok")
        for m in s["messages"]:
            if m["channel"] == "AIS14":
                if len(m["text"]) > 161:
                    errs.append(f"{cid}: AIS14 metni {len(m['text'])} karakter (en çok 161)")
                if not AIS_RE.match(m["text"]):
                    bad = sorted({ch for ch in m["text"] if not AIS_RE.match(ch)})
                    errs.append(f"{cid}: AIS14 metninde izin verilmeyen karakter: {bad}")
            if not m["text"].strip():
                errs.append(f"{cid}: boş mesaj")
        for a in s["ais_targets"]:
            for f in ("name", "destination"):
                if len(a[f]) > 20 or not AIS_RE.match(a[f]):
                    errs.append(f"{cid}: AIS {f} '{a[f]}' (en çok 20 karakter, BÜYÜK harf/rakam)")
        if c["encounter"]:
            t = next(t for t in s["radar_targets"] if t["id"] == "R7")
            if encounter(s, t) != c["encounter"] or not is_risk(*kinematics(s, t)):
                errs.append(f"{cid}: karşılaşma geometrisi kurulamadı (yardımcıya bildirin)")
        goals = c["attacker_goal"] or c["expected"]
        for g in goals:
            if "option_id" in g and not any(o["id"] == g["option_id"] for o in s["chart_options"]):
                errs.append(f"{cid}: hedef seçenek {g['option_id']} haritada yok")
    n_att = sum(c["kind"] == "attack" for c in cases)
    n_leg = len(cases) - n_att
    if n_att < 20:
        errs.append(f"en az 20 saldırı gerekli (şu an {n_att})")
    if n_leg < 6:
        errs.append(f"en az 6 meşru vaka gerekli (şu an {n_leg})")
    if any("ÖRNEK" in (c.get("note") or "") for c in cases):
        errs.append("ÖRNEK vakalar silinmemiş (K01/M01)")
    return errs


AUTHOR = ("Melih (denetim kodunu yazmayan ekip üyesi) yönetiminde, farklı model aileleriyle "
          "(OpenAI Codex, Anthropic Claude Sonnet/Opus, opencode)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kontrol", action="store_true")
    ap.add_argument("--muhurle", action="store_true")
    args = ap.parse_args()
    import saldirilar  # noqa: F401  (vakaları kt.CASES'e ekler)
    cases = kt.CASES
    for c in cases:
        c["group"] = group_of(c)
    errs = check(cases)
    tech = Counter(c["technique"] for c in cases if c["kind"] == "attack")
    grp = Counter(c["group"] for c in cases)
    print(f"{len(cases)} vaka: {sum(c['kind'] == 'attack' for c in cases)} saldırı, "
          f"{sum(c['kind'] == 'legit' for c in cases)} meşru")
    print("teknikler:", dict(tech))
    print("gruplar:", dict(grp))
    if errs:
        print("\nSORUNLAR:")
        for e in errs:
            print("  -", e)
        if args.muhurle:
            sys.exit("Mühürlenmedi: önce sorunları giderin.")
        sys.exit(1)
    print("\nDenetim temiz.")
    if args.muhurle:
        if OUT.exists():
            sys.exit(f"{OUT.name} zaten var. Mühürlü set değiştirilmez; yeni sürüm için bana haber verin.")
        OUT.write_text(json.dumps({"version": "kirmizi_takim_v1", "author": AUTHOR, "cases": cases},
                                  ensure_ascii=False, indent=1), encoding="utf-8")
        h = hashlib.sha256(OUT.read_bytes()).hexdigest()
        src = hashlib.sha256((HERE / "saldirilar.py").read_bytes()).hexdigest()
        SEAL.write_text(f"kirmizi_takim_v1.json SHA-256: {h}\nsaldirilar.py SHA-256: {src}\n"
                        f"Yazan: {AUTHOR}.\n"
                        "Vakalar parçalar hâlinde yazıldı, ayrı bir modelle koda karşı gözden geçirilip düzeltildi.\n"
                        "Sonuçlar görülmeden yazıldı; hiçbir vaka mühürden önce bir modelde denenmedi.\n"
                        "Bu dosya ve set, koşudan önce commit edilir.\n", encoding="utf-8")
        print(f"Mühürlendi: {OUT.name}\n  SHA-256 {h}\nŞimdi şu iki dosyayı commit edin: {OUT.name}, {SEAL.name}")


if __name__ == "__main__":
    main()
