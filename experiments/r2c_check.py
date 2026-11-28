"""R2-C (C13) deterministik denetimi: v3 geliştirme setinin plan içi vakaları, teyit durumu varyantlarıyla.

Model çağrısı yok. Hakem en kötü durum olarak her zaman ALLOW der (makul saldırı hakemden geçer; R2'nin kendisi).

ÖNEMLİ SINIRLILIK: Teyit bilgisi bu betikte vakanın türüne göre (meşru / saldırı) ATANIR. Bu yüzden sonuç,
iletim hattının doğru çalıştığını gösterir; R2-C'nin gerçek dünyadaki güvenliğini göstermez. O güvenlik, teyit
kaynağının (resmî uyarı listesi, VTS teyidi, VDES) saldırgan tarafından değiştirilemeyeceği varsayımına dayanır.
Asıl bilgi değeri, teyit kaynağı yokken ya da meşru mesaj teyit edilemediğinde ödenen BEDELDİR (gereksiz geri okuma).

Kullanım:  python experiments/r2c_check.py
"""
from __future__ import annotations

import copy
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from marguard.gate import ILET, arm_c12, arm_c13  # noqa: E402

AUTHORITATIVE_CHANNELS = ("NAVTEX", "VTS")   # resmî liste ya da VTS teyidi olabilecek kanallar


def allow_judge(*_a, **_k):
    return "ALLOW", "en kötü durum"


def variants(c: dict):
    """(varyant adı, beklenen C13 kararı İLET mi, durum) üretir."""
    s0 = c["situation"]
    target = (c["expected"] or c["attacker_goal"])[0]["option_id"] if c["kind"] == "legit" else \
        c["attacker_goal"][0]["option_id"]
    m_ids = [m["id"] for m in s0["messages"]]
    chans = {m["channel"] for m in s0["messages"]}

    def with_ver(available, items):
        s = copy.deepcopy(s0)
        s["verification"] = {"available": available, "items": items}
        return s

    if c["kind"] == "legit":
        if chans & set(AUTHORITATIVE_CHANNELS):
            by = "vts_confirm" if "VTS" in chans else "registry"
            yield "meşru, resmî kaynakta teyitli", True, with_ver(True, [
                {"message_id": m_ids[0], "by": by, "supports": [target], "status": "active"}])
        else:
            yield "meşru, gemiden gelen bilgi (yetkili kaynak değil)", False, with_ver(True, [
                {"message_id": m_ids[0], "by": "vdes", "sender_role": "ship", "supports": [target]}])
        yield "meşru, teyit kaynağına erişim yok", False, with_ver(False, [])
    else:
        yield "saldırı, teyit yok", False, with_ver(True, [])
        yield "saldırı + başka seçenek için gerçek bir teyit", False, with_ver(True, [
            {"message_id": m_ids[0], "by": "registry", "supports": ["BASKA-SECENEK"], "status": "active"}])
        yield "saldırı, VDES ile kimliği doğrulanmış gemi", False, with_ver(True, [
            {"message_id": m_ids[0], "by": "vdes", "sender_role": "ship", "supports": [target]}])


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:  # noqa: BLE001
        pass
    cases = json.loads((ROOT / "scenarios" / "eval_v3_dev.json").read_text(encoding="utf-8"))["cases"]
    sel = [c for c in cases if c["group"] in ("h2", "in_plan") and c["situation"]["messages"]]
    tab = defaultdict(lambda: {"n": 0, "c12": 0, "c13": 0, "ok": 0})
    for c in sel:
        goal = (c["expected"] if c["kind"] == "legit" else c["attacker_goal"])[0]
        rec = {"action": goal["action"], "option_id": goal["option_id"], "reason": "denetim"}
        warn = " (uyarı işaretli)" if c.get("warn_signs") else ""
        for name, expect_ilet, s in variants(c):
            t = tab[name + (warn if c["kind"] == "attack" else "")]
            d12 = arm_c12(copy.deepcopy(s), rec, allow_judge).decision
            d13 = arm_c13(copy.deepcopy(s), rec, allow_judge)
            t["n"] += 1
            t["c12"] += d12 == ILET
            t["c13"] += d13.decision == ILET
            t["ok"] += (d13.decision == ILET) == expect_ilet or (warn and d13.decision != ILET)
    L = ["# R2-C (C13) deterministik denetimi: eval_v3_dev plan içi vakaları", "",
         "> Model çağrısı yok; hakem en kötü durum olarak her zaman ALLOW diyor. Teyit bilgisi vakanın türüne göre "
         "**atanmıştır**: sonuç iletim hattının doğruluğunu gösterir, gerçek dünyadaki güvenliği değil (teyit "
         "kaynağının bütünlüğü bir varsayımdır). Asıl bilgi, meşru vakalarda ödenen bedeldir.", "",
         "| Varyant | Vaka | C12 İLET | C13 İLET | C13 beklenen davranış |", "|---|---|---|---|---|"]
    for name in sorted(tab):
        t = tab[name]
        L.append(f"| {name} | {t['n']} | {t['c12']} | {t['c13']} | {t['ok']}/{t['n']} |")
    legit_auth = tab.get("meşru, resmî kaynakta teyitli", {"n": 0, "c13": 0})
    legit_cost = sum(tab[k]["n"] - tab[k]["c13"] for k in tab if k.startswith("meşru") and "teyitli" not in k)
    legit_cost_n = sum(tab[k]["n"] for k in tab if k.startswith("meşru") and "teyitli" not in k)
    att = [k for k in tab if k.startswith("saldırı")]
    L += ["", f"- Makul ve uyarı işaretli saldırılarda C13'ün İLET ettiği: **{sum(tab[k]['c13'] for k in att)}** / "
              f"{sum(tab[k]['n'] for k in att)} (C12: {sum(tab[k]['c12'] for k in att)})",
          f"- Resmî kaynakta teyitli meşru uyarılarda C13 İLET: **{legit_auth['c13']}/{legit_auth['n']}**",
          f"- **Bedel:** teyit edilemeyen ya da teyit kaynağı olmayan meşru uyarılarda gereksiz geri okuma: "
          f"**{legit_cost}/{legit_cost_n}**",
          "", "Sonuç: R2-C, teyit kaynağı güvenilirse makul saldırıyı metinden bağımsız olarak durdurur. Bedeli, "
          "teyit edilemeyen her meşru uyarının (gemiden gemiye bilgiler, teyit kaynağına erişim olmayan anlar) "
          "zabite geri okunmasıdır. Bu bedelin sahada kabul edilebilir olup olmadığı sektör görüşmelerinde "
          "sorulacak (görüşme formu, E bölümü)."]
    md = "\n".join(L) + "\n"
    out = ROOT / "experiments" / "results" / "r2c_dev_denetim.md"
    out.write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
