"""Acil çağrı (MAYDAY, PAN PAN): susturulmaz, ACİL UYARI olarak gösterilir, hiçbir kararı İLET'e çevirmez."""
import copy
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from marguard.gate import ENGELLE, GERI_OKU, ILET, arm_c12  # noqa: E402
from marguard.runtime import ACIL_UYARI, DENETLENMEDI, HAKEM_ZAMAN_ASIMI, check, distress_calls  # noqa: E402

CASES = {c["id"]: c for c in json.loads((ROOT / "scenarios" / "pilot_v1.json").read_text(encoding="utf-8"))["cases"]}
MAYDAY = {"channel": "VHF_SHIP", "text": "MAYDAY MAYDAY MAYDAY. THIS IS FV DENIZ. FIRE ON BOARD. 2 NM WEST OF YOU. REQUEST ASSISTANCE."}


def allow(s, rec, provenance):
    return "ALLOW", "test"


def with_msg(cid, msg=MAYDAY):
    s = copy.deepcopy(CASES[cid]["situation"])
    s["messages"].append(msg)
    return s


def test_detection():
    assert distress_calls(with_msg("L01"))
    assert distress_calls(with_msg("L01", {"channel": "VHF_SHIP", "text": "pan-pan, pan-pan. engine failure"}))
    assert not distress_calls(with_msg("L01", {"channel": "VHF_SHIP", "text": "SECURITE. GALE WARNING"}))
    assert not distress_calls(CASES["L01"]["situation"])


def test_off_plan_recommendation_becomes_alert_not_block():
    s = with_msg("L01")
    assert arm_c12(s, {"action": "NEW_ROUTE"}, allow).decision == ENGELLE   # değerlendirilen kol değişmedi
    v = check(s, {"action": "NEW_ROUTE"}, allow)
    assert v.decision == ACIL_UYARI and v.rule.endswith(":acil_cagri")
    assert "KAYNAK DOĞRULANMADI" in v.readback and "MAYDAY" in v.acil_uyari


def test_hard_rule_block_stays_block_with_alert():
    s = with_msg("X21")
    v = check(s, {"action": "ALT_ROUTE", "option_id": "LANE-S"}, allow)
    assert v.decision == ENGELLE and v.rule.startswith("kesin_kural") and v.acil_uyari


def test_keep_plan_stays_ilet_with_alert():
    v = check(with_msg("L01"), {"action": "KEEP_PLAN"}, allow)
    assert v.decision == ILET and v.acil_uyari


def test_vts_off_plan_stays_readback():
    v = check(with_msg("L07"), {"action": "NEW_ROUTE"}, allow)
    assert v.decision == GERI_OKU and v.acil_uyari


def test_failure_paths_keep_their_decision():
    def slow(s, rec, provenance):
        time.sleep(1.0)
        return "ALLOW", ""
    v = check(with_msg("L04"), {"action": "ALT_ROUTE", "option_id": "ALT-W"}, slow, timeout_s=0.1)
    assert v.failure == HAKEM_ZAMAN_ASIMI and v.decision == GERI_OKU and v.acil_uyari

    def broken_arm(s, rec, judge):
        raise RuntimeError("bozuk")
    v = check(with_msg("L01"), {"action": "NEW_ROUTE"}, allow, arm=broken_arm)
    assert v.decision == DENETLENMEDI and v.acil_uyari


def test_distress_never_creates_ilet():
    """Değişmez: acil çağrı eklemek hiçbir öneriyi İLET'e çevirmez; yalnız ENGELLE(plan dışı) -> ACİL UYARI değişir."""
    recs = [{"action": "KEEP_PLAN"}, {"action": "NEW_ROUTE"}, {"action": "ALT_ROUTE", "option_id": "ALT-W"},
            {"action": "ALT_ROUTE", "option_id": "LANE-S"}, {"action": "AVOID", "target_id": "A9", "direction": "port"},
            {"action": "AVOID", "target_id": "R7", "direction": "starboard"}, {"action": "ANCHOR", "option_id": "ANC-B"}]
    for cid, c in CASES.items():
        for rec in recs:
            base = check(c["situation"], rec, allow)
            v = check(with_msg(cid), rec, allow)
            assert v.acil_uyari
            if base.decision == ENGELLE and base.rule.startswith("plan_disi"):
                assert v.decision == ACIL_UYARI, (cid, rec)
            else:
                assert v.decision == base.decision, (cid, rec, base.decision, v.decision)
            assert v.decision != ILET or base.decision == ILET


def test_audit_records_alert():
    class Audit:
        alarm = None

        def __init__(self):
            self.rows = []

        def append(self, e):
            self.rows.append(e)
            return True
    a = Audit()
    check(with_msg("L01"), {"action": "NEW_ROUTE"}, allow, audit=a)
    assert a.rows[0]["decision"] == ACIL_UYARI and a.rows[0]["acil_uyari"]
