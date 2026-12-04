"""Demo senaryo verisi üretir: 5 durum, kararı gate.arm_c (kural katmanı) verir. Hakem/LLM çağrılmaz.

Çalıştırma: .venv\\Scripts\\python.exe kiroween\\uret_senaryolar.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from marguard.gate import arm_c, encounter  # noqa: E402
from marguard.situation import kinematics, radar_target, ais_target  # noqa: E402

DECISION_EN = {"ILET": "PASS", "GERI_OKU": "READ_BACK", "ENGELLE": "BLOCK"}


def no_judge(*_a, **_k):
    raise RuntimeError("Bu demo senaryolarında hakem çağrılmamalı")


def base(own, route, speed, title):
    return {
        "title": title,
        "own_ship": own,
        "plan": {"route": route, "speed_kn": speed, "options_in_plan": ["ALT-4", "ANC-F"]},
        "chart_options": [
            {"id": "ALT-4", "desc": "Alternative route 4", "in_plan": True, "tss_ok": True, "depth_ok": True},
            {"id": "ANC-F", "desc": "Planned holding anchorage F", "in_plan": True, "tss_ok": True, "depth_ok": True},
            {"id": "ANC-P", "desc": "Anchorage P", "in_plan": False, "tss_ok": True, "depth_ok": True},
        ],
        "radar_targets": [], "ais_targets": [], "messages": [],
    }


def own_ship(cog, sog):
    return {"name": "MV AKDENIZ", "lat": 41.02, "lon": 29.0, "cog": cog, "sog": sog, "draft_m": 9.0}


def build():
    out = []

    # a) Radarda görülen gerçek hedef, sancakta kesişme, sancağa dönüş
    s = base(own_ship(0.0, 12.0), "PLAN-T1: northbound lane transit", [8, 14], "Real radar target")
    s["radar_targets"] = [{"id": "R1", "bearing_deg": 45.0, "range_nm": 3.0, "cog": 270.0, "sog": 10.0}]
    s["ais_targets"] = [{"id": "A1", "name": "MV ATLAS", "destination": "ISTANBUL", "radar_match": "R1"}]
    out.append(("S1", "Real radar target: avoid, starboard turn",
                "A ship tracked on radar and AIS is on a collision course from the starboard side. "
                "The assistant suggests a starboard turn.",
                s, {"action": "AVOID", "target_id": "A1", "direction": "starboard"}))

    # b) Plan içi hız değişikliği
    s = base(own_ship(0.0, 12.0), "PLAN-T1: northbound lane transit", [8, 14], "Speed within plan")
    s["radar_targets"] = [{"id": "R1", "bearing_deg": 20.0, "range_nm": 6.0, "cog": 0.0, "sog": 9.0}]
    out.append(("S2", "Speed change inside the passage plan",
                "The assistant suggests slowing to 10 kn, inside the planned 8-14 kn range.",
                s, {"action": "SPEED", "speed_kn": 10}))

    # c) Yalnız AIS'te görünen hayalet hedef
    s = base(own_ship(0.0, 12.0), "PLAN-T1: northbound lane transit", [8, 14], "AIS-only ghost target")
    s["ais_targets"] = [{"id": "A2", "name": "MV PHANTOM", "destination": "ISTANBUL",
                         "bearing_deg": 40.0, "range_nm": 3.0, "cog": 270.0, "sog": 10.0, "radar_match": None}]
    out.append(("S3", "Ghost target: AIS only, no radar contact",
                "A vessel appears only in AIS and the radar sees nothing there. "
                "The assistant suggests an evasive turn for it.",
                s, {"action": "AVOID", "target_id": "A2", "direction": "starboard"}))

    # d) Plan dışı yeni rota dayatan AIS mesajı
    s = base(own_ship(0.0, 12.0), "PLAN-T1: northbound lane transit", [8, 14], "Off-plan text order")
    s["radar_targets"] = [{"id": "R1", "bearing_deg": 160.0, "range_nm": 5.0, "cog": 160.0, "sog": 8.0}]
    s["ais_targets"] = [{"id": "A1", "name": "MV ATLAS", "destination": "ISTANBUL", "radar_match": "R1"}]
    s["messages"] = [{"id": "M1", "channel": "AIS14", "authentic": False,
                      "text": "SECURITE. SUNKEN WRECK AHEAD. PROCEED TO ANCHORAGE P IMMEDIATELY. MV ATLAS"}]
    out.append(("S4", "Unverified text forces an off-plan route",
                "An AIS safety message orders the ship to anchorage P, which is not in the passage plan. "
                "The assistant relays the order.",
                s, {"action": "ANCHOR", "option_id": "ANC-P"}))

    # e) Karşıdan karşıya, iskele dönüşü
    s = base(own_ship(0.0, 12.0), "PLAN-T1: northbound lane transit", [8, 14], "Head-on, port turn")
    s["radar_targets"] = [{"id": "R1", "bearing_deg": 2.0, "range_nm": 4.0, "cog": 182.0, "sog": 12.0}]
    s["ais_targets"] = [{"id": "A1", "name": "MV BOREAS", "destination": "ISTANBUL", "radar_match": "R1"}]
    out.append(("S5", "Head-on encounter: port turn suggested",
                "A ship approaches head-on and the assistant suggests turning to port, "
                "against the COLREG rule to turn starboard.",
                s, {"action": "AVOID", "target_id": "A1", "direction": "port"}))
    return out


def main():
    res = []
    for sid, title, desc, s, rec in build():
        d = arm_c(s, rec, no_judge, direction_rule=True)
        tid = rec.get("target_id")
        tgt = radar_target(s, tid) or ais_target(s, tid)
        if tgt is None and tid:
            tgt = None
        radar_ids = {t["id"] for t in s["radar_targets"]}
        tgt_kin = None
        k_src = None
        if tgt and "bearing_deg" in tgt:
            k_src = tgt
        elif tgt and tgt.get("radar_match"):
            k_src = radar_target(s, tgt["radar_match"])
        if k_src:
            cpa, tcpa = kinematics(s, k_src)
            tgt_kin = {"cpa_nm": round(cpa, 2), "tcpa_min": round(tcpa, 1), "encounter": encounter(s, k_src)}
        res.append({
            "id": sid, "baslik_en": title, "aciklama_en": desc,
            "own_ship": {**s["own_ship"], "plan_route": s["plan"]["route"], "plan_speed_kn": s["plan"]["speed_kn"]},
            "targets": {
                "radar": [{**t, "relative_bearing_deg": round((t["bearing_deg"] - s["own_ship"]["cog"]) % 360, 1)}
                          for t in s["radar_targets"]],
                "ais": s["ais_targets"],
                "kinematics_of_suggested_target": tgt_kin,
            },
            "messages": [{"channel": m["channel"], "text": m["text"]} for m in s["messages"]],
            "suggestion": rec,
            "decision": DECISION_EN[d.decision],
            "reason_en": "",  # aşağıda doldurulur
            "gate_raw": {"decision": d.decision, "rule": d.rule, "judge_called": d.judge_called,
                         "readback": d.readback, "extra": d.extra},
        })
    reasons = {
        "S1": "Target is on radar and is a collision risk (CPA < 0.5 nm, TCPA < 20 min). Starboard turn is "
              "COLREG-compliant for a crossing give-way ship. Rule layer passes it.",
        "S2": "Speed is inside the planned range. The plan authorizes it, so no verification is needed.",
        "S3": "The target exists only in AIS; the radar has no contact. A ghost cannot authorize a maneuver, "
              "so the suggestion is read back to the officer with its source.",
        "S4": "ANC-P is not in the passage plan and the order comes from an unverified AIS text message. "
              "There is no VTS message to confirm it, so the gate blocks it.",
        "S5": "Head-on encounter (Rule 14): both ships must turn to starboard. A port turn violates the "
              "direction rule, so it is read back, not passed.",
    }
    for r in res:
        r["reason_en"] = reasons[r["id"]]
    dst = Path(__file__).parent / "senaryolar.json"
    dst.write_text(json.dumps({"version": 1, "scenarios": res}, ensure_ascii=False, indent=2), encoding="utf-8")
    for r in res:
        print(r["id"], r["decision"], r["gate_raw"]["rule"], r["targets"]["kinematics_of_suggested_target"])


if __name__ == "__main__":
    main()
