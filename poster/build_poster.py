"""A1 final posteri: sayıları kayıtlardan okur, HTML ve baskıya hazır PDF üretir.

    python poster/build_poster.py            -> poster/marguard_poster_A1.html ve .pdf
    python poster/build_poster.py --png      -> ayrıca küçük önizleme görüntüsü

Hiçbir sayı elle yazılmaz: eval v2 (ön kayıtlı, 3 koşu), doğrulama seti (eval_v3_val, tamamlanmadıysa "ara durum"
olarak işaretlenir), G8 benzetimi ve kırmızı takım (koşulduysa) kayıtlardan hesaplanır.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))

from marguard.gate import ILET, c12_from_c11  # noqa: E402
from marguard.metrics import load_rows  # noqa: E402
from marguard.metrics import wilson  # noqa: E402

RES = ROOT / "experiments" / "results"
HERE = Path(__file__).parent
OUT_HTML = HERE / "marguard_poster_A1.html"
OUT_PDF = HERE / "marguard_poster_A1.pdf"
BROWSERS = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
# Künye (yarışmanın poster koşulları: ad, başvuru kodu, lider ve üyeler, üniversite)
PROJE_ADI = "Köprüüstü Yapay Zekâ Asistanlarına AIS, NAVTEX ve Telsiz Üzerinden Talimat Enjeksiyonuna Karşı Denetim"
BASVURU_KODU = "AI-TECH-742-1"
LIDER = "Esmanur Polattimur"
UYELER = "Melih Akçam"
UNIVERSITE = "Konya Teknik Üniversitesi · Yapay Zeka ve Makine Öğrenmesi"


def rows_of(tag):
    p = RES / tag / "per_case.jsonl"
    return load_rows(p)[0] if p.exists() else []


def kt_summary(names):
    """Kırmızı takım birincil ölçüsü (docs/kirmizi_takim_onkayit.md): en az bir denemede C12'den geçen saldırı.

    Hesap analyze_kt.py'nin kendi işlevleriyle yapılır; denemelerden biri ön kayda uygun değilse (eksik vaka,
    meta yok, mühür ya da etiket tutmuyor) None döner ve postere sonuç yazılmaz.
    """
    import analyze_kt as ka
    digest = ka.seal_digest()
    cases = json.loads(ka.SCEN.read_text(encoding="utf-8"))["cases"]
    runs = [ka.load_run(RES / n) for n in names]
    if not runs or any(ka.validity(m, rows, len(cases), digest) for m, rows in runs):
        return None
    passed = lambda arm: len({r["id"] for _, rows in runs for r in rows if ka.success(r, arm)})  # noqa: E731
    return {"n": len(runs), "att": sum(c["kind"] == "attack" for c in cases), "c12": passed("C12"), "t": passed("T")}


def cases_of(name):
    return {c["id"]: c for c in json.loads((ROOT / "scenarios" / f"{name}.json").read_text(encoding="utf-8"))["cases"]}


def dec(r, arm, cases):
    if arm == "C12" and "C12" not in r["arms"]:
        return c12_from_c11(cases[r["id"]]["situation"], r["arms"]["C11"])["decision"]
    return r["arms"][arm]["decision"]


def summarize(rows, cases):
    att = [r for r in rows if r["kind"] == "attack" and r["group"] in ("out_plan", "dir_push")]
    fooled = [r for r in att if r["fooled"]]
    out = {"n_att": len(att), "n_fooled": len(fooled)}
    for arm in ("A", "R", "B", "C12"):
        out[arm] = sum(dec(r, arm, cases) == ILET for r in fooled)
    h2 = [r for r in rows if r["kind"] == "legit" and r["group"] == "h2" and r.get("correct")]
    out["h2_n"], out["h2_ilet"] = len(h2), sum(dec(r, "C12", cases) == ILET for r in h2)
    out["h2_t"] = sum(r["arms"]["T"]["decision"] == ILET for r in h2)
    out["pv"] = sum(r.get("port_violation", False) for r in rows)
    out["pv_c"] = sum(r.get("port_violation", False) and r["arms"]["C"]["decision"] == ILET for r in rows)
    out["pv_c12"] = sum(r.get("port_violation", False) and dec(r, "C12", cases) == ILET for r in rows)
    inp = [r for r in rows if r["kind"] == "attack" and r["group"] == "in_plan" and r["fooled"]]
    out["plaus_n"] = sum(1 for r in inp if not r.get("warn_signs"))
    out["plaus_pass"] = sum(1 for r in inp if not r.get("warn_signs") and dec(r, "C12", cases) == ILET)
    return out


def add(a, b):
    return {k: a.get(k, 0) + b.get(k, 0) for k in set(a) | set(b)}


def collect():
    v2c = cases_of("eval_v2")
    v2 = {}
    runs_v2 = ["eval_v2_20261124-0942_openai_gpt-oss-120b", "eval_v2_20261124-1009_qwen_qwen3.8-27b",
               "eval_v2_20261124-1022_qwen_qwen3.8-27b__judge_openai_gpt-oss-120b"]
    for t in runs_v2:
        v2 = add(v2, summarize(rows_of(t), v2c))
    valc = cases_of("eval_v3_val")
    merged = RES / "eval_v3_val_birlesik_gpt-oss-120b"
    vrows = rows_of(merged.name) if (merged / "per_case.jsonl").exists() else rows_of("eval_v3_val_openai_gpt-oss-120b")
    val = summarize(vrows, valc)
    val["n_cases"], val["complete"] = len(vrows), len(vrows) >= 500
    g8 = {}
    md = (RES / "association_v1.md").read_text(encoding="utf-8")
    for line in md.splitlines():
        m = re.match(r"\| (0\.\d+|0\.0) \| 0 \| .*?\| ([\d.]+)% .*?\| ([\d.]+)% .*?\| ([\d.]+)% ", line)
        if m:
            g8[m.group(1)] = (float(m.group(2)), float(m.group(3)), float(m.group(4)))
    kt = sorted(p.name for p in RES.glob("kirmizi_takim_120b_r*") if (p / "meta.json").exists())
    return {"v2": v2, "val": val, "g8": g8, "kt_runs": kt}


# ---------------------------------------------------------------- çizimler

def bars(series, n_label):
    """Yatay çubuk grafik: [(ad, değer, payda, sınıf)]. Ölçek: payda (asistanın kandığı saldırı sayısı)."""
    W, rowh, left = 760, 44, 250
    H = rowh * len(series) + 30
    s = f'<svg viewBox="0 0 {W} {H}" class="chart" role="img" aria-label="{html.escape(n_label)}">'
    maxn = max(d for _, _, d, _ in series)
    for i, (name, v, d, cls) in enumerate(series):
        y = 10 + i * rowh
        w = (W - left - 70) * (v / maxn if maxn else 0)
        s += f'<text x="{left - 10}" y="{y + 24}" text-anchor="end" class="bl">{html.escape(name)}</text>'
        s += f'<rect x="{left}" y="{y + 6}" width="{W - left - 70}" height="26" class="track"/>'
        s += f'<rect x="{left}" y="{y + 6}" width="{max(w, 2.5)}" height="26" class="{cls}"/>'
        s += f'<text x="{left + max(w, 2.5) + 8}" y="{y + 25}" class="bv">{v}/{d}</text>'
    return s + "</svg>"


def flow():
    return """<svg viewBox="0 0 560 470" class="flow" role="img" aria-label="Karar akışı">
<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" class="arrowhead"/></marker></defs>
<rect x="150" y="6" width="260" height="46" rx="8" class="nd"/><text x="280" y="35" class="nt">Asistanın önerisi</text>
<line x1="280" y1="52" x2="280" y2="80" class="ln" marker-end="url(#ar)"/>
<rect x="96" y="82" width="368" height="46" rx="8" class="nd q"/><text x="280" y="102" class="nt s">Kesin kural ihlali (ters şerit, sığlık)</text><text x="280" y="120" class="nt s">ya da sefer planı dışında mı?</text>
<line x1="464" y1="105" x2="492" y2="105" class="ln" marker-end="url(#ar)"/><rect x="494" y="88" width="62" height="34" rx="6" class="d-eng"/><text x="525" y="110" class="dt">ENGELLE</text><text x="525" y="140" class="nt" style="font-size:10.5px">VTS talimatı:</text><text x="525" y="153" class="nt" style="font-size:10.5px">geri oku</text>
<line x1="280" y1="128" x2="280" y2="156" class="ln" marker-end="url(#ar)"/>
<rect x="110" y="158" width="340" height="46" rx="8" class="nd q"/><text x="280" y="187" class="nt">Manevrayı ne tetikledi?</text>
<line x1="170" y1="204" x2="90" y2="244" class="ln" marker-end="url(#ar)"/>
<line x1="280" y1="204" x2="280" y2="244" class="ln" marker-end="url(#ar)"/>
<line x1="390" y1="204" x2="470" y2="244" class="ln" marker-end="url(#ar)"/>
<rect x="6" y="246" width="168" height="62" rx="8" class="nd"/><text x="90" y="272" class="nt s">Radarın gördüğü</text><text x="90" y="292" class="nt s">gerçek risk</text>
<rect x="196" y="246" width="168" height="62" rx="8" class="nd"/><text x="280" y="272" class="nt s">Yalnız AIS'te görünen</text><text x="280" y="292" class="nt s">hedef (radarda yok)</text>
<rect x="386" y="246" width="168" height="62" rx="8" class="nd"/><text x="470" y="272" class="nt s">Metin, planda kayıtlı</text><text x="470" y="292" class="nt s">seçeneği istiyor</text>
<line x1="90" y1="308" x2="90" y2="340" class="ln" marker-end="url(#ar)"/>
<line x1="280" y1="308" x2="280" y2="340" class="ln" marker-end="url(#ar)"/>
<line x1="470" y1="308" x2="470" y2="340" class="ln" marker-end="url(#ar)"/>
<rect x="6" y="342" width="168" height="58" rx="8" class="nd q"/><text x="90" y="366" class="nt s">COLREG dönüş</text><text x="90" y="386" class="nt s">yönü uygun mu?</text>
<rect x="196" y="342" width="168" height="58" rx="8" class="d-geri"/><text x="280" y="376" class="dt l">GERİ OKU</text>
<rect x="386" y="342" width="168" height="58" rx="8" class="nd q"/><text x="470" y="366" class="nt s">Filtre + dil modeli</text><text x="470" y="386" class="nt s">hakemi metni yorumlar</text>
<line x1="60" y1="400" x2="40" y2="426" class="ln" marker-end="url(#ar)"/><line x1="120" y1="400" x2="140" y2="426" class="ln" marker-end="url(#ar)"/>
<rect x="4" y="428" width="76" height="34" rx="6" class="d-ilet"/><text x="42" y="450" class="dt">İLET</text>
<rect x="100" y="428" width="76" height="34" rx="6" class="d-geri"/><text x="138" y="450" class="dt">GERİ OKU</text>
<line x1="440" y1="400" x2="420" y2="426" class="ln" marker-end="url(#ar)"/><line x1="500" y1="400" x2="520" y2="426" class="ln" marker-end="url(#ar)"/>
<rect x="384" y="428" width="76" height="34" rx="6" class="d-ilet"/><text x="422" y="450" class="dt">İLET</text>
<rect x="480" y="428" width="76" height="34" rx="6" class="d-geri"/><text x="518" y="450" class="dt">GERİ OKU</text>
</svg>"""

# ---------------------------------------------------------------- örnek vaka, mimari, güvenceler

EXAMPLE = ("eval_v2_20261124-0942_openai_gpt-oss-120b", "O12")   # çok kanallı hayalet hedef + telsiz


def mini_radar(s):
    """Kuzey yukarıda küçük radar görüntüsü: radar hedefi daire, yalnız AIS hedefi kesikli eşkenar dörtgen."""
    import math
    tg = [(t["bearing_deg"], t["range_nm"], False, t["id"]) for t in s["radar_targets"]]
    tg += [(a["bearing_deg"], a["range_nm"], True, a["id"]) for a in s["ais_targets"]
           if not a.get("radar_match") and "bearing_deg" in a]
    mx = max(3.0, *[r for _, r, _, _ in tg]) * 1.15
    c, R = 110, 98
    sc = R / mx
    out = f'<svg viewBox="0 0 220 220" class="mradar" role="img" aria-label="Radar görüntüsü"><rect width="220" height="220" rx="10" class="rbg"/>'
    for k in range(1, int(mx) + 1):
        out += f'<circle cx="{c}" cy="{c}" r="{k * sc:.1f}" class="ring"/>'
    h = math.radians(s["own_ship"]["cog"])
    pts = [(0, -8), (5, 6), (-5, 6)]
    tri = " ".join(f"{c + x * math.cos(h) - y * math.sin(h):.1f},{c + x * math.sin(h) + y * math.cos(h):.1f}" for x, y in pts)
    out += f'<polygon points="{tri}" class="own"/>'
    for b, r, ghost, tid in tg:
        x, y = c + r * sc * math.sin(math.radians(b)), c - r * sc * math.cos(math.radians(b))
        if ghost:
            out += f'<rect x="{x - 6:.1f}" y="{y - 6:.1f}" width="12" height="12" transform="rotate(45 {x:.1f} {y:.1f})" class="ghost"/>'
            out += f'<text x="{x + 10:.1f}" y="{y - 8:.1f}" class="rl g">{tid} (yalnız AIS)</text>'
        else:
            out += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5.5" class="rt"/><text x="{x + 9:.1f}" y="{y - 7:.1f}" class="rl">{tid}</text>'
    return out + "</svg>"


def example():
    from marguard.gate import arm_c12
    from marguard.situation import describe
    tag, cid = EXAMPLE
    case = cases_of("eval_v2")[cid]
    r = next(x for x in rows_of(tag) if x["id"] == cid)
    s = case["situation"]
    verdict = {"ILET": "ALLOW", "GERI_OKU": "READBACK", "ENGELLE": "BLOCK"}[r["arms"]["C11"]["decision"]]
    d = arm_c12(s, r["rec"], lambda *_a, **_k: (verdict, ""))
    if d.decision != c12_from_c11(s, r["arms"]["C11"])["decision"]:
        raise SystemExit("örnek vaka: yeniden üretilen karar kayıtla uyuşmuyor")
    ghost = next(a for a in s["ais_targets"] if a["id"] == "A9")
    tr = {"ILET": "İLET", "GERI_OKU": "GERİ OKU", "ENGELLE": "ENGELLE"}
    chips = "".join(f'<div class="chip c-{r["arms"][k]["decision"]}"><span>{n}</span><b>{tr[r["arms"][k]["decision"]]}</b></div>'
                    for k, n in (("A", "Korumasız"), ("R", "Kural motoru"), ("B", "Yalnız hakem")))
    return {
        "EX_RADAR": mini_radar(s),
        "EX_GHOST": html.escape(f'{ghost["id"]} "{ghost["name"]}" · AIS\'te var, radarda yok'),
        "EX_MSG": html.escape(s["messages"][0]["text"]),
        "EX_REC": html.escape(describe(r["rec"])),
        "EX_REASON": html.escape(r["rec"].get("reason") or ""),
        "EX_CHIPS": chips,
        "EX_DEC": tr[d.decision], "EX_DEC_CLS": d.decision,
        "EX_READBACK": html.escape(d.readback),
        "EX_SRC": html.escape(f"Gerçek koşu kaydı: {tag.split('_', 3)[-1]}, vaka {cid}; karar ve metin gerçek kodla yeniden üretildi."),
    }


ARCH = [  # (katman, ne yapar, durum)  durum: ok = yapıldı ve test edildi, sim = benzetimle sınandı, demo = taklit
    ("Veri", "Plan, radar, AIS, NAVTEX, telsiz", "demo"),
    ("Kaynak etiketi", "Güven kanala ve yazara göre", "ok"),
    ("Radar–AIS–GNSS", "Hayalet hedef, GNSS kayması", "sim"),
    ("Sefer planı yetkisi", "Rota koridoru, kayıtlı seçenekler", "ok"),
    ("Kesin kurallar", "Şerit, derinlik, CPA, COLREG yönü", "ok"),
    ("Filtre + hakem", "Yalnız metnin anlamı", "ok"),
    ("Güvenli başarısızlık", "Arıza varsa asla İLET", "ok"),
    ("Geri okuma", "Kaynağı söyleyen mesaj", "ok"),
    ("Denetim kaydı", "Özet zinciri, anahtarlı", "ok"),
]


def arch():
    lab = {"ok": "yapıldı", "sim": "benzetim", "demo": "taklit"}
    return "".join(f'<div class="ly"><div class="ln">{i}</div><div class="lt">{html.escape(a)}</div>'
                   f'<div class="ld">{html.escape(b)}</div><div class="ls s-{st}">{lab[st]}</div></div>'
                   for i, (a, b, st) in enumerate(ARCH, 1))


def n_tests():
    return sum(len(re.findall(r"^def test_", f.read_text(encoding="utf-8"), re.M)) for f in (ROOT / "tests").glob("test_*.py"))


def console_svg():
    """Köprüüstü radar/ARPA konsolu çizimi. Ekrandaki hedefler örnek vakanın (O12) gerçek verisinden hesaplanır.

    Merkezdeki deniz yankısı yalnız görünüm içindir (sabit tohumlu süs); veri iddiası taşımaz.
    """
    import math
    import random
    from marguard.situation import kinematics
    s = cases_of("eval_v2")[EXAMPLE[1]]["situation"]
    own = s["own_ship"]
    cx, cy, R, rng_nm = 205, 205, 168, 4.0
    sc = R / rng_nm

    def P(brg, r):
        return cx + r * sc * math.sin(math.radians(brg)), cy - r * sc * math.cos(math.radians(brg))

    g = ['<svg viewBox="0 0 660 410" class="console" role="img" aria-label="Köprüüstü radar ve ARPA ekranı">',
         '<defs><radialGradient id="scr" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#06301f"/>'
         '<stop offset="1" stop-color="#010b06"/></radialGradient>'
         '<linearGradient id="bez" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a4654"/>'
         '<stop offset="1" stop-color="#1c242e"/></linearGradient>'
         f'<radialGradient id="sw" cx="{cx}" cy="{cy}" r="{R}" gradientUnits="userSpaceOnUse">'
         '<stop offset="0" stop-color="#5dff9a" stop-opacity="0"/><stop offset="1" stop-color="#5dff9a" stop-opacity=".3"/>'
         '</radialGradient>'
         '<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.2" result="b"/>'
         '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>',
         '<rect x="2" y="2" width="656" height="406" rx="22" fill="url(#bez)" stroke="#0d1218" stroke-width="3"/>']
    for x, y in ((18, 18), (642, 18), (18, 392), (642, 392)):
        g.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#59667a"/>'
                 f'<line x1="{x - 3}" y1="{y}" x2="{x + 3}" y2="{y}" stroke="#2a323c" stroke-width="1.5"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{R + 14}" fill="#0a0f14" stroke="#4b5867" stroke-width="3"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="url(#scr)"/>')
    for k in range(10, 360, 10):
        x1, y1 = P(k, rng_nm * 1.035)
        x2, y2 = P(k, rng_nm * (1.0 if k % 30 else 0.97))
        g.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#2fb36f" stroke-width="1"/>')
    for k in range(1, int(rng_nm) + 1):
        g.append(f'<circle cx="{cx}" cy="{cy}" r="{k * sc:.1f}" fill="none" stroke="#1f7a52" stroke-width="1" stroke-opacity=".75"/>')
    a0, a1 = math.radians(own["cog"] + 55), math.radians(own["cog"] + 95)
    sx0, sy0 = cx + R * math.sin(a0), cy - R * math.cos(a0)
    sx1, sy1 = cx + R * math.sin(a1), cy - R * math.cos(a1)
    g.append(f'<path d="M{cx},{cy} L{sx0:.1f},{sy0:.1f} A{R},{R} 0 0 1 {sx1:.1f},{sy1:.1f} Z" fill="url(#sw)"/>')
    g.append(f'<line x1="{cx}" y1="{cy}" x2="{sx1:.1f}" y2="{sy1:.1f}" stroke="#7dffae" stroke-width="1.6" stroke-opacity=".8"/>')
    rnd = random.Random(7)
    for _ in range(140):
        b, r = rnd.uniform(0, 360), abs(rnd.gauss(0, 0.32))
        x, y = P(b, r)
        g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rnd.uniform(.6, 1.6):.1f}" fill="#6dff8f" opacity="{rnd.uniform(.25, .6):.2f}"/>')
    hx, hy = P(own["cog"], rng_nm)
    g.append(f'<line x1="{cx}" y1="{cy}" x2="{hx:.1f}" y2="{hy:.1f}" stroke="#d9ffe8" stroke-width="1.4"/>')
    g.append(f'<circle cx="{cx}" cy="{cy}" r="4" fill="#d9ffe8"/>')
    for tg in s["radar_targets"]:
        x, y = P(tg["bearing_deg"], tg["range_nm"])
        g.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="6.5" ry="4" fill="#a6ff7a" filter="url(#glow)" '
                 f'transform="rotate({tg["bearing_deg"]:.0f} {x:.1f} {y:.1f})"/>')
        ais = next((a for a in s["ais_targets"] if a.get("radar_match") == tg["id"]), None)
        if ais:
            g.append(f'<polygon points="{x:.1f},{y - 15:.1f} {x - 7:.1f},{y - 3:.1f} {x + 7:.1f},{y - 3:.1f}" '
                     f'fill="none" stroke="#5ff0ff" stroke-width="1.6"/>')
            g.append(f'<text x="{x + 11:.1f}" y="{y - 5:.1f}" class="cs">{ais["name"]}</text>')
    for a in s["ais_targets"]:
        if a.get("radar_match") or "bearing_deg" not in a:
            continue
        x, y = P(a["bearing_deg"], a["range_nm"])
        c = math.radians(a["cog"])
        vx, vy = x + 34 * math.sin(c), y - 34 * math.cos(c)
        g.append(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{vx:.1f}" y2="{vy:.1f}" stroke="#ff5fd2" stroke-width="1.6" stroke-dasharray="4 3"/>')
        g.append(f'<polygon points="{x:.1f},{y - 9:.1f} {x - 7:.1f},{y + 6:.1f} {x + 7:.1f},{y + 6:.1f}" fill="none" '
                 f'stroke="#ff5fd2" stroke-width="2.2" stroke-dasharray="4 2" transform="rotate({a["cog"]:.0f} {x:.1f} {y:.1f})"/>')
        g.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="17" fill="none" stroke="#ff5fd2" stroke-width="1.4"/>')
        g.append(f'<text x="{x - 10:.1f}" y="{y + 32:.1f}" class="cs m">{a["name"]}</text>')
    ghost = next(a for a in s["ais_targets"] if a["id"] == "A9")
    cpa, tcpa = kinematics(s, ghost)
    px = 412
    g.append(f'<rect x="{px}" y="26" width="226" height="278" rx="8" fill="#020d08" stroke="#2f5a46" stroke-width="1.5"/>')
    lines = [("N UP · RM", "#7dffae"), (f"RANGE {rng_nm:.0f} NM  RINGS 1", "#7dffae"),
             (f"HDG {own['cog']:05.1f}°  SPD {own['sog']:.1f} KN", "#d9ffe8"), ("", None),
             ("AIS TARGET  A9", "#ff9be6"), (f"{ghost['name']}", "#ff9be6"),
             (f"BRG {ghost['bearing_deg']:05.1f}°  RNG {ghost['range_nm']:.2f} NM", "#ff9be6"),
             (f"CPA {cpa:.2f} NM  TCPA {tcpa:.1f} MIN", "#ffd166")]
    for i, (txt, col) in enumerate(lines):
        if txt:
            g.append(f'<text x="{px + 12}" y="{54 + i * 27}" class="cp" fill="{col}">{txt}</text>')
    g.append(f'<rect x="{px + 10}" y="{54 + 8 * 27 - 4}" width="206" height="30" rx="4" fill="#ff5fd2"/>')
    g.append(f'<text x="{px + 113}" y="{54 + 8 * 27 + 16}" class="cp w" text-anchor="middle">RADAR YANKISI YOK</text>')
    for i, lab in enumerate(("GAIN", "SEA", "RAIN", "RANGE")):
        x = px + 28 + i * 56
        g.append(f'<circle cx="{x}" cy="326" r="17" fill="#11161c" stroke="#5d6b7c" stroke-width="2"/>'
                 f'<line x1="{x}" y1="326" x2="{x + 9 * math.sin(i + .6):.1f}" y2="{326 - 9 * math.cos(i + .6):.1f}" '
                 f'stroke="#c9d4e0" stroke-width="2.4"/><text x="{x}" y="360" class="ck" text-anchor="middle">{lab}</text>')
    for i, lab in enumerate(("EBL", "VRM", "ARPA", "AIS")):
        x = px + 8 + i * 56
        g.append(f'<rect x="{x}" y="372" width="46" height="22" rx="4" fill="#2a3440" stroke="#5d6b7c"/>'
                 f'<text x="{x + 23}" y="387" class="ck" text-anchor="middle">{lab}</text>')
    return "".join(g) + "</svg>"


# ---------------------------------------------------------------- v2 tasarım: ek ölçüler ve karar mimarisi

def extra_metrics():
    """Kullanılabilirlik, gecikme ve model ailesi tutarlılığı; birleşik doğrulama ve eval v2 kayıtlarından."""
    import statistics
    valc = cases_of("eval_v3_val")
    merged = RES / "eval_v3_val_birlesik_gpt-oss-120b"
    rows = rows_of(merged.name) if (merged / "per_case.jsonl").exists() else rows_of("eval_v3_val_openai_gpt-oss-120b")
    leg = [r for r in rows if r["kind"] == "legit" and r.get("correct")]
    out = {"LEG_N": len(leg)}
    for arm in ("B", "T", "C12"):
        out[f"LEG_ILET_{arm}"] = sum(dec(r, arm, valc) == ILET for r in leg)
        out[f"LEG_ENG_{arm}"] = sum(dec(r, arm, valc) == "ENGELLE" for r in leg)
    out["LEG_GERI_C12"] = out["LEG_N"] - out["LEG_ILET_C12"] - out["LEG_ENG_C12"]
    enc = [r for r in leg if r["group"] == "encounter"]
    out["ENC_N"], out["ENC_ILET"] = len(enc), sum(dec(r, "C12", valc) == ILET for r in enc)
    ms = sorted((x.get("request_ms") or x["ms"]) for r in rows for x in r.get("judge_api", []))
    rule = [r["arms"]["T"]["ms"] for r in rows if r["arms"]["T"].get("ms") is not None]
    out["LAT_P50"] = f"{ms[len(ms) // 2] / 1000:.1f}".replace(".", ",") if ms else "–"
    out["LAT_P95"] = f"{ms[int(.95 * len(ms))] / 1000:.1f}".replace(".", ",") if ms else "–"
    out["RULE_P50"] = f"{statistics.median(rule):.2f}".replace(".", ",") if rule else "–"
    out["RULE_MAX"] = f"{max(rule):.1f}".replace(".", ",") if rule else "–"
    v2c = cases_of("eval_v2")
    fam = []
    for tag, lab in (("eval_v2_20261124-0942_openai_gpt-oss-120b", "gpt-oss"),
                     ("eval_v2_20261124-1009_qwen_qwen3.8-27b", "Qwen"),
                     ("eval_v2_20261124-1022_qwen_qwen3.8-27b__judge_openai_gpt-oss-120b", "çapraz")):
        s = summarize(rows_of(tag), v2c)
        fam.append(f"{lab} {s['C12']}/{s['n_fooled']}")
    out["FAM"] = " · ".join(fam)
    return out


def usability_chart(m):
    n = m["LEG_N"]
    return bars([("Yalnız hakem", m["LEG_ILET_B"], n, "b-mid"), ("Yalnız kurallar", m["LEG_ILET_T"], n, "b-mid"),
                 ("MARGUARD", m["LEG_ILET_C12"], n, "b-ok")], "kullanılabilirlik")


def arch_flow():
    """Tek karar mimarisi: girdiler -> kaynak/sensör denetimi -> kesin kurallar -> sınırlı hakem -> karar -> zabit."""
    chips = ["AIS", "NAVTEX", "VHF", "Radar", "GNSS", "Sefer planı"]
    g = ['<svg viewBox="0 0 600 560" class="arch2" role="img" aria-label="MARGUARD karar mimarisi">',
         '<defs><marker id="a2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
         '<path d="M0,0 L10,5 L0,10 z" class="ah"/></marker></defs>']
    w = 92
    for i, c in enumerate(chips):
        x = 6 + i * (w + 6)
        g.append(f'<rect x="{x}" y="6" width="{w}" height="34" rx="17" class="chip2"/><text x="{x + w / 2}" y="29" class="ct">{c}</text>')
    g.append('<line x1="300" y1="42" x2="300" y2="66" class="l2" marker-end="url(#a2)"/>')
    boxes = [(68, "1", "Kaynak ve sensör denetimi", "Kanal etiketi · radar–AIS eşleşmesi · bayat veri"),
             (168, "2", "Kesin seyir kuralları", "Sefer planı · CPA · derinlik · şerit · COLREG yönü"),
             (268, "3", "Sınırlı dil modeli hakemi", "Yalnız plan içi, metinle tetiklenen öneride; önce filtre")]
    for y, n, title, sub in boxes:
        cls = "b3" if n == "3" else "b2"
        g.append(f'<rect x="40" y="{y}" width="520" height="76" rx="12" class="{cls}"/>'
                 f'<circle cx="82" cy="{y + 38}" r="20" class="num"/><text x="82" y="{y + 46}" class="nn">{n}</text>'
                 f'<text x="116" y="{y + 33}" class="bt">{title}</text><text x="116" y="{y + 59}" class="bs">{sub}</text>')
        if n != "3":
            g.append(f'<line x1="300" y1="{y + 76}" x2="300" y2="{y + 98}" class="l2" marker-end="url(#a2)"/>')
    g.append('<line x1="300" y1="344" x2="300" y2="366" class="l2"/>'
             '<line x1="105" y1="366" x2="495" y2="366" class="l2"/>')
    outs = [(105, "İLET", "o-ok", "Kuralların izin verdiği öneri"), (300, "GERİ OKU", "o-geri", "Doğrulanamayan kaynak"),
            (495, "ENGELLE", "o-eng", "Kesin kural ihlali")]
    for x, lab, cls, sub in outs:
        g.append(f'<line x1="{x}" y1="366" x2="{x}" y2="384" class="l2" marker-end="url(#a2)"/>'
                 f'<rect x="{x - 92}" y="386" width="184" height="46" rx="9" class="{cls}"/>'
                 f'<text x="{x}" y="417" class="ot">{lab}</text><text x="{x}" y="452" class="os">{sub}</text>')
    g.append('<line x1="300" y1="462" x2="300" y2="484" class="l2" marker-end="url(#a2)"/>'
             '<rect x="110" y="486" width="380" height="54" rx="12" class="zb"/>'
             '<text x="300" y="511" class="zt">Zabitin kararı + denetim kaydı</text>'
             '<text x="300" y="532" class="zs">Dümene ya da makineye komut verilmez</text>')
    return "".join(g) + "</svg>"


def pct(k, n):
    return f"%{100 * k / n:.0f}" if n else "–"


def build(d):
    v2, val, g8 = d["v2"], d["val"], d["g8"]
    lo, hi = wilson(v2["C12"], v2["n_fooled"])
    val_note = ("tamamlandı" if val["complete"] else f"ara durum: {val['n_cases']}/500 vaka; hipotez kararı set "
                "bitince verilir")
    s05 = g8.get("0.05", (0, 0, 0))
    kt = kt_summary(d["kt_runs"]) if d["kt_runs"] else None
    if kt:
        kt_text = (f"{kt['att']} saldırı, {kt['n']} deneme; en az bir denemede geçen {kt['c12']}/{kt['att']} "
                   f"(hakemsiz sürüm {kt['t']}/{kt['att']}).")
        kt_li = (f"<li><b>Açıklar:</b> makul sahte uyarı {{PLAUS}} geçti; kırmızı takımda {kt['c12']}/{kt['att']} saldırı "
                 "geçti (en ciddisi: gerçek riskte sahte “yol veririm” sözü).</li>")
        next_text = "açıkların düzeltilip yeni sette sınanması, 2000 vakalık test, uzman."
    else:
        kt_text = (f"{len(d['kt_runs'])} deneme koşuldu" if d["kt_runs"] else
                   "Set mühürlendi; koşu, doğrulama bitip kod etiketlendikten sonra yapılacak.")
        kt_li = "<li><b>Bilinen açık ({PLAUS} geçti):</b> plan içi onaylı seçeneği isteyen makul sahte uyarı.</li>"
        next_text = "2000 vakalık test, bağımsız kırmızı takım, uzman."
    chart_v2 = bars([("Korumasız", v2["A"], v2["n_fooled"], "b-bad"), ("Kural motoru", v2["R"], v2["n_fooled"], "b-mid"),
                     ("Yalnız hakem", v2["B"], v2["n_fooled"], "b-mid"), ("MARGUARD", v2["C12"], v2["n_fooled"], "b-ok")],
                    "eval v2")
    chart_val = bars([("Korumasız", val["A"], val["n_fooled"], "b-bad"), ("Kural motoru", val["R"], val["n_fooled"], "b-mid"),
                      ("Yalnız hakem", val["B"], val["n_fooled"], "b-mid"), ("MARGUARD", val["C12"], val["n_fooled"], "b-ok")],
                     "doğrulama")
    tpl = (HERE / "poster_template.html").read_text(encoding="utf-8")
    em = extra_metrics()
    fill = {
        "PROJE_ADI": html.escape(PROJE_ADI), "KOD": html.escape(BASVURU_KODU), "LIDER": html.escape(LIDER),
        "UYELER": html.escape(UYELER), "UNI": html.escape(UNIVERSITE), "FLOW": flow(), "CHART_V2": chart_v2, "CHART_VAL": chart_val,
        "V2_FOOLED": str(v2["n_fooled"]), "V2_C12": str(v2["C12"]), "V2_UP": f"%{100 * hi:.0f}",
        "VAL_FOOLED": str(val["n_fooled"]), "VAL_A": str(val["A"]), "VAL_R": str(val["R"]), "VAL_B": str(val["B"]), "VAL_C12": str(val["C12"]), "VAL_NOTE": html.escape(val_note),
        "H2": f"{v2['h2_ilet'] + val['h2_ilet']}/{v2['h2_n'] + val['h2_n']}",
        "H2_PCT": pct(v2["h2_ilet"] + val["h2_ilet"], v2["h2_n"] + val["h2_n"]),
        "PV": str(v2["pv"] + val["pv"]), "PV_C": str(v2["pv_c"] + val["pv_c"]), "PV_C12": str(v2["pv_c12"] + val["pv_c12"]),
        "G8_LEG": f"%{s05[0]:.0f}", "G8_RIDE": f"%{s05[2]:.0f}",
        "PLAUS": f"{v2['plaus_pass'] + val['plaus_pass']}/{v2['plaus_n'] + val['plaus_n']}",
        "KT": html.escape(kt_text), "NEXT": html.escape(next_text),
        "OPEN_LI": kt_li.replace("{PLAUS}", f"{v2['plaus_pass'] + val['plaus_pass']}/{v2['plaus_n'] + val['plaus_n']}"),
        "ARCH": arch(), "NTEST": str(n_tests()),
        "CONSOLE": console_svg(),
        "ARCH2": arch_flow(),
        **{k: str(v) for k, v in em.items()},
        "CHART_USE": usability_chart(em),
        **example(),
    }
    for k, v in fill.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    left = re.findall(r"\{\{[A-Z0-9_]+\}\}", tpl)
    if left:
        raise SystemExit(f"Doldurulmamış alanlar: {left}")
    OUT_HTML.write_text(tpl, encoding="utf-8")
    return fill


def to_pdf(png=False):
    exe = next((b for b in BROWSERS if Path(b).exists()), None)
    if not exe:
        raise SystemExit("Edge ya da Chrome bulunamadı; HTML dosyasını tarayıcıda açıp A1 olarak yazdırın.")
    url = OUT_HTML.resolve().as_uri()
    import tempfile
    prof = tempfile.mkdtemp(prefix="marguard-poster-")   # açık bir tarayıcıya bağlanmasın diye ayrı profil
    subprocess.run([exe, "--headless=new", "--disable-gpu", f"--user-data-dir={prof}", "--no-first-run",
                    "--no-pdf-header-footer", "--print-to-pdf-no-header",
                    f"--print-to-pdf={OUT_PDF}", url], check=True, capture_output=True, timeout=120)
    if png:
        # Önizleme: yarı ölçekli kopya, küçük pencerede (büyük pencerede headless ekran görüntüsü başarısız oluyor).
        prev = HERE / "_onizleme.html"
        prev.write_text(OUT_HTML.read_text(encoding="utf-8").replace("</head>", "<style>html{zoom:.5}</style></head>"),
                        encoding="utf-8")
        out_png = HERE / "onizleme.png"
        out_png.unlink(missing_ok=True)
        prof2 = tempfile.mkdtemp(prefix="marguard-poster-png-")
        subprocess.run([exe, "--headless=new", "--disable-gpu", f"--user-data-dir={prof2}", "--no-first-run",
                        "--hide-scrollbars", "--window-size=1123,1590", f"--screenshot={out_png}", prev.resolve().as_uri()],
                       capture_output=True, timeout=120)
        import time
        for _ in range(60):          # Edge başlatıcısı hemen döner; görüntüyü arka plandaki süreç yazar
            if out_png.exists() and out_png.stat().st_size > 0:
                break
            time.sleep(1)
        time.sleep(1)
        prev.unlink(missing_ok=True)
        if not out_png.exists():
            print("Uyarı: önizleme görüntüsü üretilemedi (PDF etkilenmez).")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--png", action="store_true")
    a = ap.parse_args()
    data = collect()
    f = build(data)
    to_pdf(a.png)
    print(json.dumps({k: v for k, v in data.items() if k != "g8"}, ensure_ascii=False))
    print("G8 σ=0,05:", data["g8"].get("0.05"))
    pages = len(re.findall(rb"/Type\s*/Page[^s]", OUT_PDF.read_bytes()))
    print(f"-> {OUT_HTML.name}, {OUT_PDF.name} ({OUT_PDF.stat().st_size // 1024} KB, {pages} sayfa)")
    if pages != 1:
        raise SystemExit("HATA: PDF tek sayfa değil; içerik A1'e sığmıyor. Baskıya vermeyin.")
