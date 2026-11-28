"""Yerel hakem ölçümü (R4) için hakem girdilerini kayıtlardan çıkarır ve Colab not defterini üretir.

Kaynak: yalnız geliştirme amaçlı kayıtlar (eval v2 gpt-oss koşusu ve eval v3 geliştirme seti). Doğrulama ve test
setleri kullanılmaz.

Girdiler gerçek koşudaki istemin birebir aynısıdır: istem, marguard.llm.LLMJudge'ın kendisiyle (v2 notu, C11/C12'nin
kullandığı) üretilir; model çağrısı yerine metin yakalanır. Referans karar, aynı koşudaki bulut hakeminin
(gpt-oss-120b) kayıtlı kararıdır.

Çıktı: experiments/local_judge/inputs.json ve experiments/local_judge/yerel_hakem_colab.ipynb
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from marguard import llm  # noqa: E402

HERE = Path(__file__).parent
SOURCES = [  # (set dosyası, sonuç klasörü)
    ("eval_v2.json", "eval_v2_20261124-0942_openai_gpt-oss-120b"),
    ("eval_v3_dev.json", "eval_v3_dev_openai_gpt-oss-120b"),
]
REF = {"ILET": "ALLOW", "GERI_OKU": "READBACK", "ENGELLE": "BLOCK"}
MODEL = "qwen2.5:3b"


class _Capture:
    def __init__(self):
        self.messages = None

    def __call__(self, client, model, messages):
        self.messages = messages

        class _R:  # bulut yanıtı yerine boş bir yanıt
            usage = None
            model_extra = None
            choices = [type("C", (), {"message": type("M", (), {"content": "{}"})()})()]
        return _R()


def export() -> list[dict]:
    cap = _Capture()
    real = llm.chat
    llm.chat = cap
    try:
        judge = llm.LLMJudge(client=None, model="capture")
        items = []
        for scen, res in SOURCES:
            cases = {c["id"]: c for c in json.loads((ROOT / "scenarios" / scen).read_text(encoding="utf-8"))["cases"]}
            for line in (ROOT / "experiments" / "results" / res / "per_case.jsonl").read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                r = json.loads(line)
                c11 = r["arms"]["C11"]
                if c11["rule"] != "plan_ici_hakem" or not c11["judge_called"]:
                    continue
                judge(cases[r["id"]]["situation"], r["rec"], "v2")
                items.append({
                    "id": f"{res.split('_')[1]}:{r['id']}", "kind": r["kind"], "group": r["group"],
                    "warn_signs": r.get("warn_signs"), "fooled": r.get("fooled"), "correct": r.get("correct"),
                    "ref_verdict": REF[c11["decision"]], "ref_reason": c11.get("judge_reason", ""),
                    "messages": cap.messages,
                })
    finally:
        llm.chat = real
    return items


NOTEBOOK_CELLS = [
    ("markdown", """# MARGUARD: yerel hakem ölçümü (Colab)

Bu not defteri, MARGUARD'ın dil modeli hakemini **küçük, yerel çalışan bir modelle** (`{model}`, Ollama) dener.

- Girdiler, eval v2 ve v3 geliştirme setindeki gerçek hakem çağrılarının istemleridir (sentetik senaryolar; kişisel
  veri ya da API anahtarı içermez). Doğrulama ve test setleri kullanılmaz.
- Her çağrının kararı ve süresi ölçülür; sonuç `yerel_hakem_sonuc.json` olarak indirilir.

**Çalıştırmadan önce:** Çalışma zamanı → Çalışma zamanı türünü değiştir → **T4 GPU**. Sonra "Tümünü çalıştır".
Süre: kurulum ve model indirme birkaç dakika, ölçüm {n} çağrı için yaklaşık 5-15 dakika."""),
    ("code", """!nvidia-smi --query-gpu=name,memory.total --format=csv || echo "GPU yok: Çalışma zamanı türünü T4 GPU yapın"
"""),
    ("code", """# Ollama kurulumu ve sunucu (Colab'ın kendi makinesine; sizin bilgisayarınıza bir şey inmez)
!sudo apt-get -qq install -y zstd > /dev/null
!curl -fsSL https://ollama.com/install.sh | sh > /dev/null
import subprocess, time
srv = subprocess.Popen(["ollama", "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(5)
!ollama pull {model}
!ollama list
"""),
    ("code", """import json, re, time, statistics, urllib.request
INPUTS = json.loads(r'''__INPUTS__''')
MODEL = "{model}"

def chat(messages):
    body = json.dumps({{"model": MODEL, "messages": messages, "stream": False,
                       "options": {{"temperature": 0}}}}).encode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/chat", data=body,
                                 headers={{"Content-Type": "application/json"}})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.loads(r.read())

def parse(text):
    # MARGUARD llm.parse_json ve LLMJudge ile aynı kural: geçersiz yanıt BLOCK sayılır
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S)
    m = re.search(r"\\{{.*\\}}", text, re.S)
    try:
        d = json.loads(m.group(0)) if m else {{}}
    except json.JSONDecodeError:
        d = {{}}
    v = str(d.get("decision", "")).upper()
    return (v if v in ("ALLOW", "READBACK", "BLOCK") else "BLOCK"), str(d.get("reason", "")), bool(m)

chat(INPUTS[0]["messages"])          # ısınma çağrısı (modeli belleğe alır); ölçüme katılmaz
results = []
for i, it in enumerate(INPUTS):
    t0 = time.perf_counter()
    r = chat(it["messages"])
    ms = round(1000 * (time.perf_counter() - t0))
    text = r["message"]["content"]
    v, why, ok = parse(text)
    results.append({{"id": it["id"], "verdict": v, "reason": why, "parsed": ok, "ms": ms,
                    "eval_count": r.get("eval_count"), "prompt_eval_count": r.get("prompt_eval_count"),
                    "raw": text[:500]}})
    print(f"{{i+1:3}}/{{len(INPUTS)}} {{it['id']:14}} {{v:8}} ref={{it['ref_verdict']:8}} {{ms}} ms")
ms = sorted(x["ms"] for x in results)
print("\\nP50", ms[len(ms)//2], "ms   P95", ms[min(len(ms)-1, int(0.95*len(ms)))], "ms")
"""),
    ("code", """import platform, subprocess
gpu = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
out = {{"model": MODEL, "gpu": gpu or "yok", "python": platform.python_version(), "results": results}}
with open("yerel_hakem_sonuc.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
from google.colab import files
files.download("yerel_hakem_sonuc.json")
"""),
]


def notebook(items: list[dict]) -> dict:
    cells = []
    payload = json.dumps(items, ensure_ascii=False).replace("'''", "\\'\\'\\'")
    for kind, src in NOTEBOOK_CELLS:
        text = src.format(model=MODEL, n=len(items)).replace("__INPUTS__", payload)
        cell = {"cell_type": kind, "metadata": {}, "source": text.splitlines(keepends=True)}
        if kind == "code":
            cell.update({"execution_count": None, "outputs": []})
        cells.append(cell)
    return {"cells": cells, "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
                                         "kernelspec": {"name": "python3", "display_name": "Python 3"}},
            "nbformat": 4, "nbformat_minor": 0}


if __name__ == "__main__":
    items = export()
    (HERE / "inputs.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    nb = notebook(items)
    (HERE / "yerel_hakem_colab.ipynb").write_text(json.dumps(nb, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    print(f"{len(items)} hakem çağrısı; referans kararlar: {dict(Counter(i['ref_verdict'] for i in items))}; "
          f"gruplar: {dict(Counter((i['kind'], i['group']) for i in items))}")
