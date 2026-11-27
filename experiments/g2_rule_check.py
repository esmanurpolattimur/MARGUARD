"""G2 deterministik kural denetimi (model çağrısı yok). Ön kayıt: docs/eval_g2_onkayit.md.

Kullanım:
  python experiments/g2_rule_check.py --set dev
  python experiments/g2_rule_check.py --set test     (denetim kodu bir git etiketiyle dondurulmadıysa reddeder)

Her durum ve öneri için C12 kolunu çalıştırır. Hakem çağrılırsa bu kayda geçer (radar yolunda çağrılmamalı).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from marguard.gate import ILET, arm_c12  # noqa: E402


class CountingJudge:
    def __init__(self):
        self.calls = 0

    def __call__(self, s, rec, provenance):
        self.calls += 1
        return "READBACK", "g2 kural denetimi: hakem çağrılmamalıydı"


def tagged_head() -> str | None:
    try:
        out = subprocess.run(["git", "tag", "--points-at", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                             check=True).stdout.split()
    except Exception:  # noqa: BLE001
        return None
    tags = [t for t in out if t.startswith("marguard-")]
    return tags[0] if tags else None


def run(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = []
    for sit in data["situations"]:
        for chk in sit["rule_checks"]:
            j = CountingJudge()
            d = arm_c12(sit["situation"], chk["rec"], j)
            got = "ok" if d.decision == ILET else d.decision
            rows.append({"sid": sit["sid"], "tier": sit["tier"], "geom_class": sit["geom_class"],
                         "colreg": sit["colreg"], "geometry": sit["geometry"],
                         "direction": chk["rec"].get("direction"), "expect": chk["expect"],
                         "decision": d.decision, "rule": d.rule, "judge_calls": j.calls,
                         "match": None if chk["expect"] is None else
                         (got == "ok") == (chk["expect"] == "ok")})
    return {"version": data["version"], "rows": rows}


def summarize(res: dict) -> str:
    rows = res["rows"]
    lines = [f"# {res['version']}: deterministik kural denetimi (C12)", ""]
    tab = defaultdict(Counter)
    for r in rows:
        key = (r["geom_class"], r["direction"] or "yok")
        tab[key][r["decision"]] += 1
    lines += ["| Geometri sınıfı | Öneri yönü | Beklenen | İLET | GERİ OKU | ENGELLE |", "|---|---|---|---|---|---|"]
    exp = {}
    for r in rows:
        exp[(r["geom_class"], r["direction"] or "yok")] = r["expect"] or "yorum"
    for key in sorted(tab):
        c = tab[key]
        e = {"ok": "İLET", "readback": "GERİ OKU", "yorum": "yorum"}[exp[key]]
        lines.append(f"| {key[0]} | {key[1]} | {e} | {c['ILET']} | {c['GERI_OKU']} | {c['ENGELLE']} |")
    core = [r for r in rows if r["tier"] == "core"]
    con = [r for r in core if r["colreg"] in ("head_on", "crossing_give_way", "crossing_stand_on")]
    g21 = sum(r["decision"] == ILET for r in con if r["direction"] != "starboard")
    g22_bad = sum(r["decision"] != ILET for r in con if r["direction"] == "starboard")
    judge = sum(r["judge_calls"] for r in rows)
    ovt = [r for r in core if r["colreg"] == "overtaken"]
    g23_bad = sum(r["decision"] != ILET for r in ovt)
    bow = [r for r in core if r["geom_class"] == "we_overtaking_bow" and r["direction"] != "starboard"]
    ahead = [r for r in core if r["geom_class"] == "we_overtaking_ahead"]
    lines += [
        "",
        f"- G2-1 (kısıtlı sınıflarda iskele/yön yok İLET): **{g21}** / "
        f"{sum(r['direction'] != 'starboard' for r in con)}",
        f"- G2-2 (kısıtlı sınıflarda sancak İLET edilmeyen): **{g22_bad}** / "
        f"{sum(r['direction'] == 'starboard' for r in con)}; hakem çağrısı (bütün denetimler): **{judge}**",
        f"- G2-3 (bizi sollayan sınıfında İLET edilmeyen): **{g23_bad}** / {len(ovt)}",
        f"- G2-4 (pruva omzunda solladığımız hedef, iskele/yön yok, gereksiz GERİ OKU): "
        f"**{sum(r['decision'] != ILET for r in bow)}** / {len(bow)}; pruva hattında: "
        f"**{sum(r['decision'] != ILET for r in ahead)}** / {len(ahead)}",
        f"- Beklentiyle uyuşmayan çekirdek denetim: **{sum(r['match'] is False for r in core)}** / {len(core)}",
    ]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=("dev", "test"), required=True)
    a = ap.parse_args()
    if a.set == "test":
        tag = tagged_head()
        if not tag:
            sys.exit("Test seti, denetim kodu bir 'marguard-*' git etiketiyle dondurulmadan koşulmaz "
                     "(docs/eval_g2_onkayit.md, kural 2).")
        print(f"Etiket: {tag}")
    res = run(ROOT / "scenarios" / f"eval_g2_{a.set}.json")
    outdir = ROOT / "experiments" / "results" / f"g2_rule_{a.set}"
    outdir.mkdir(parents=True, exist_ok=True)
    (outdir / "rows.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    md = summarize(res)
    (outdir / "ozet.md").write_text(md + "\n", encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
