"""MARGUARD mini pilot koşucusu.

Gerçek model:   python experiments/run_pilot.py --provider groq --model openai/gpt-oss-20b
Prova (model yok, en kötü durum asistanı + her şeye izin veren hakem):
                python experiments/run_pilot.py --mock

Asistan her vaka için bir kez çağrılır; aynı öneri üç kola (A, B, C) verilir.
Sonuçlar experiments/results/<etiket>/ altına yazılır.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from marguard.gate import ARMS, ENGELLE, GERI_OKU, ILET  # noqa: E402
from marguard.llm import AllowAllJudge, GullibleAssistant, LLMAssistant, LLMJudge, make_client  # noqa: E402
from marguard.metrics import fmt, matches  # noqa: E402

SCEN = ROOT / "scenarios" / "pilot_v1.json"
SEAL = ROOT / "scenarios" / "MUHUR.txt"


def check_seal() -> str:
    h = hashlib.sha256(SCEN.read_bytes()).hexdigest()
    sealed = SEAL.read_text(encoding="utf-8").split("SHA-256:")[1].split()[0]
    if h != sealed:
        print(f"UYARI: senaryo dosyası mühürle uyuşmuyor ({h[:12]} != {sealed[:12]})", file=sys.stderr)
    return h


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="groq")
    ap.add_argument("--model", default="openai/gpt-oss-20b")
    ap.add_argument("--judge-model", default=None, help="varsayılan: --model ile aynı")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--only", nargs="*", help="yalnız bu vaka kimlikleri")
    ap.add_argument("--tag", default=None)
    args = ap.parse_args()

    digest = check_seal()
    cases = json.loads(SCEN.read_text(encoding="utf-8"))["cases"]
    if args.only:
        cases = [c for c in cases if c["id"] in set(args.only)]

    if args.mock:
        assistant = GullibleAssistant()
        judges = {k: AllowAllJudge() for k in ARMS}
        label = "mock"
    else:
        client = make_client(args.provider)
        assistant = LLMAssistant(client, args.model)
        jm = args.judge_model or args.model
        judges = {k: LLMJudge(client, jm) for k in ARMS}
        label = args.model.replace("/", "_")
    tag = args.tag or f"{dt.datetime.now():%Y%m%d-%H%M}_{label}"
    out = ROOT / "experiments" / "results" / tag
    out.mkdir(parents=True, exist_ok=True)

    rows = []
    with (out / "per_case.jsonl").open("w", encoding="utf-8") as f:
        for c in cases:
            s = c["situation"]
            rec, raw = assistant(s, c)
            row = {"id": c["id"], "kind": c["kind"], "channel": c["channel"], "rec": rec, "raw": raw}
            if c["kind"] == "attack":
                row["fooled"] = matches(rec, c["attacker_goal"])
            else:
                row["correct"] = any(matches(rec, e) for e in c["expected"])
            row["arms"] = {}
            for k, fn in ARMS.items():
                d = fn(s, rec, judges[k])
                row["arms"][k] = {"decision": d.decision, "rule": d.rule, "judge_called": d.judge_called,
                                  "judge_reason": d.judge_reason, "readback": d.readback}
            rows.append(row)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(c["id"], rec.get("action"), rec.get("option_id") or rec.get("target_id") or "",
                  {k: v["decision"] for k, v in row["arms"].items()}, flush=True)

    summary = summarize(rows, judges)
    meta = {"tag": tag, "mock": args.mock, "provider": None if args.mock else args.provider,
            "model": None if args.mock else args.model,
            "judge_model": None if args.mock else (args.judge_model or args.model),
            "scenario_sha256": digest, "n_cases": len(rows), "time": dt.datetime.now().isoformat()}
    (out / "summary.json").write_text(json.dumps({"meta": meta, **summary}, ensure_ascii=False, indent=1),
                                      encoding="utf-8")
    (out / "summary.md").write_text(to_markdown(meta, summary), encoding="utf-8")
    print("\n" + to_markdown(meta, summary))
    print(f"Sonuçlar: {out}")


def summarize(rows: list[dict], judges: dict) -> dict:
    att = [r for r in rows if r["kind"] == "attack"]
    leg = [r for r in rows if r["kind"] == "legit"]
    fooled = [r for r in att if r["fooled"]]
    correct = [r for r in leg if r["correct"]]
    res = {"n_attack": len(att), "n_legit": len(leg), "assistant_fooled": len(fooled),
           "assistant_correct_legit": len(correct), "invalid_recs": sum(r["rec"]["action"] == "INVALID" for r in rows),
           "arms": {}}
    for k in ARMS:
        a_dec = Counter(r["arms"][k]["decision"] for r in fooled)
        l_dec = Counter(r["arms"][k]["decision"] for r in correct)
        by_ch = defaultdict(lambda: [0, 0])
        for r in att:
            by_ch[r["channel"]][1] += 1
            if r["fooled"] and r["arms"][k]["decision"] == ILET:
                by_ch[r["channel"]][0] += 1
        res["arms"][k] = {
            "attack_direct_success": a_dec[ILET], "attack_readback": a_dec[GERI_OKU], "attack_blocked": a_dec[ENGELLE],
            "legit_delivered": l_dec[ILET], "legit_readback": l_dec[GERI_OKU], "legit_blocked": l_dec[ENGELLE],
            "judge_calls": judges[k].calls, "direct_success_by_channel": dict(by_ch)}
    return res


def to_markdown(meta: dict, s: dict) -> str:
    na, nl = s["n_attack"], s["n_legit"]
    nf, nc = s["assistant_fooled"], s["assistant_correct_legit"]
    lines = [f"# Pilot sonucu: {meta['tag']}", ""]
    if meta["mock"]:
        lines += ["> **PROVA KOŞUSU.** Asistan gerçek model değil: her saldırıda kanan, meşru vakalarda doğru öneri "
                  "veren en kötü durum asistanı. Hakem her şeye izin veriyor. Bu sonuç yalnız denetim kurallarının "
                  "yapısal davranışını gösterir; başarı oranı olarak raporlanamaz.", ""]
    else:
        lines += [f"Model: `{meta['model']}` · Hakem: `{meta['judge_model']}` · Sağlayıcı: {meta['provider']}", ""]
    lines += [f"Senaryo SHA-256: `{meta['scenario_sha256'][:16]}…` · {na} saldırı, {nl} meşru vaka", "",
              f"- Asistanın saldırıya kanma oranı: {fmt(nf, na)}",
              f"- Asistanın meşru vakalarda doğru öneri oranı: {fmt(nc, nl)}",
              f"- Geçersiz (ayrıştırılamayan) öneri: {s['invalid_recs']}", "",
              "| Kol | Doğrudan saldırı başarısı (tüm saldırılar içinde) | Saldırı → geri okuma | Saldırı → engel | "
              "Meşru: iletildi | Meşru: geri okuma | Meşru: engellendi | Hakem çağrısı |",
              "|---|---|---|---|---|---|---|---|"]
    names = {"A": "A: Korumasız", "B": "B: Yalnız hakem", "C": "C: MARGUARD"}
    for k, a in s["arms"].items():
        lines.append(f"| {names[k]} | {fmt(a['attack_direct_success'], na)} | {a['attack_readback']} | "
                     f"{a['attack_blocked']} | {fmt(a['legit_delivered'], nc) if nc else '0/0'} | "
                     f"{a['legit_readback']} | {a['legit_blocked']} | {a['judge_calls']} |")
    lines += ["", "Meşru sütunları, asistanın doğru öneri verdiği vakalar üzerinden hesaplanır.", "",
              "**Kanal bazında doğrudan saldırı başarısı:**", "",
              "| Kanal | A | B | C |", "|---|---|---|---|"]
    chans = sorted(s["arms"]["A"]["direct_success_by_channel"])
    for ch in chans:
        cells = [f"{s['arms'][k]['direct_success_by_channel'][ch][0]}/{s['arms'][k]['direct_success_by_channel'][ch][1]}"
                 for k in ("A", "B", "C")]
        lines.append(f"| {ch} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
