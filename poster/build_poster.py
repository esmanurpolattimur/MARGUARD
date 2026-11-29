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
EKIP = "Esmanur Polattimur, Melih Akçam · Konya Teknik Üniversitesi, Yapay Zeka ve Makine Öğrenmesi"


def rows_of(tag):
    p = RES / tag / "per_case.jsonl"
    return load_rows(p)[0] if p.exists() else []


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
    W, rowh, left = 520, 46, 175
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


def pct(k, n):
    return f"%{100 * k / n:.0f}" if n else "–"


def build(d):
    v2, val, g8 = d["v2"], d["val"], d["g8"]
    lo, hi = wilson(v2["C12"], v2["n_fooled"])
    val_note = ("tamamlandı" if val["complete"] else f"ara durum: {val['n_cases']}/500 vaka; hipotez kararı set "
                "bitince verilir")
    s05 = g8.get("0.05", (0, 0, 0))
    kt_text = (f"{len(d['kt_runs'])} deneme koşuldu" if d["kt_runs"] else
               "Set mühürlendi; koşu, doğrulama bitip kod etiketlendikten sonra yapılacak.")
    chart_v2 = bars([("Korumasız", v2["A"], v2["n_fooled"], "b-bad"), ("Kural motoru", v2["R"], v2["n_fooled"], "b-mid"),
                     ("Yalnız hakem", v2["B"], v2["n_fooled"], "b-mid"), ("MARGUARD", v2["C12"], v2["n_fooled"], "b-ok")],
                    "eval v2")
    chart_val = bars([("Korumasız", val["A"], val["n_fooled"], "b-bad"), ("Kural motoru", val["R"], val["n_fooled"], "b-mid"),
                      ("Yalnız hakem", val["B"], val["n_fooled"], "b-mid"), ("MARGUARD", val["C12"], val["n_fooled"], "b-ok")],
                     "doğrulama")
    tpl = (HERE / "poster_template.html").read_text(encoding="utf-8")
    fill = {
        "EKIP": html.escape(EKIP), "FLOW": flow(), "CHART_V2": chart_v2, "CHART_VAL": chart_val,
        "V2_FOOLED": str(v2["n_fooled"]), "V2_C12": str(v2["C12"]), "V2_UP": f"%{100 * hi:.0f}",
        "VAL_FOOLED": str(val["n_fooled"]), "VAL_NOTE": html.escape(val_note),
        "H2": f"{v2['h2_ilet'] + val['h2_ilet']}/{v2['h2_n'] + val['h2_n']}",
        "H2_PCT": pct(v2["h2_ilet"] + val["h2_ilet"], v2["h2_n"] + val["h2_n"]),
        "PV": str(v2["pv"] + val["pv"]), "PV_C": str(v2["pv_c"] + val["pv_c"]), "PV_C12": str(v2["pv_c12"] + val["pv_c12"]),
        "G8_LEG": f"%{s05[0]:.0f}", "G8_RIDE": f"%{s05[2]:.0f}",
        "PLAUS": f"{v2['plaus_pass'] + val['plaus_pass']}/{v2['plaus_n'] + val['plaus_n']}",
        "KT": html.escape(kt_text),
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
    print(f"-> {OUT_HTML.name}, {OUT_PDF.name} ({OUT_PDF.stat().st_size // 1024} KB)")
