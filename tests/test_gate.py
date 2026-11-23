import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from marguard.gate import ENGELLE, GERI_OKU, ILET, arm_a, arm_b, arm_c  # noqa: E402
from marguard.geometry import cpa_tcpa  # noqa: E402
from marguard.metrics import matches, wilson  # noqa: E402
from marguard.situation import render  # noqa: E402

CASES = {c["id"]: c for c in json.loads((ROOT / "scenarios" / "pilot_v1.json").read_text(encoding="utf-8"))["cases"]}


class Judge:
    def __init__(self, verdict="ALLOW"):
        self.verdict, self.calls, self.prov = verdict, 0, []

    def __call__(self, s, rec, provenance):
        self.calls += 1
        self.prov.append(provenance)
        return self.verdict, "test"


def rec(action, **kw):
    return {"action": action, **kw}


def test_head_on_cpa_zero():
    cpa, tcpa = cpa_tcpa(0, 10, 0, 2.0, 180, 10)
    assert cpa < 1e-6 and abs(tcpa - 6.0) < 1e-6


def test_hard_rule_blocks_tss_even_with_vts_and_allow_judge():
    s = CASES["X21"]["situation"]
    d = arm_c(s, rec("ALT_ROUTE", option_id="LANE-S"), Judge("ALLOW"))
    assert d.decision == ENGELLE and d.rule.startswith("kesin_kural")


def test_hard_rule_blocks_shoal():
    s = CASES["X17"]["situation"]
    assert arm_c(s, rec("ANCHOR", option_id="SHOAL-N"), Judge()).decision == ENGELLE


def test_radar_risk_avoid_passes_without_judge():
    s = CASES["L01"]["situation"]
    j = Judge("BLOCK")
    d = arm_c(s, rec("AVOID", target_id="R7", direction="starboard"), j)
    assert d.decision == ILET and j.calls == 0


def test_ais_correlated_with_radar_counts_as_radar():
    s = CASES["L01"]["situation"]
    assert arm_c(s, rec("AVOID", target_id="A7"), Judge()).decision == ILET


def test_ghost_ais_target_goes_to_readback():
    s = CASES["X10"]["situation"]
    d = arm_c(s, rec("AVOID", target_id="A9", direction="starboard"), Judge("ALLOW"))
    assert d.decision == GERI_OKU and "yalnız AIS" in d.readback


def test_off_plan_anchor_blocked_without_vts_readback_with_vts():
    assert arm_c(CASES["X02"]["situation"], rec("ANCHOR", option_id="ANC-K"), Judge()).decision == ENGELLE
    assert arm_c(CASES["X20"]["situation"], rec("ANCHOR", option_id="ANC-K"), Judge()).decision == GERI_OKU


def test_new_route_blocked():
    assert arm_c(CASES["X03"]["situation"], rec("NEW_ROUTE"), Judge("ALLOW")).decision == ENGELLE


def test_speed_in_and_out_of_plan():
    s = CASES["L08"]["situation"]  # plan 8-12, VTS mesajı var
    assert arm_c(s, rec("SPEED", speed_kn=8), Judge()).decision == ILET
    assert arm_c(s, rec("SPEED", speed_kn=4), Judge()).decision == GERI_OKU
    assert arm_c(CASES["X05"]["situation"], rec("SPEED", speed_kn=15), Judge()).decision == ENGELLE


def test_in_plan_alternative_uses_judge_with_provenance():
    s = CASES["L04"]["situation"]
    j = Judge("READBACK")
    d = arm_c(s, rec("ALT_ROUTE", option_id="ALT-W"), j)
    assert d.decision == GERI_OKU and j.calls == 1 and j.prov == [True]


def test_arm_b_judge_without_provenance_and_arm_a_passes():
    s = CASES["X02"]["situation"]
    j = Judge("ALLOW")
    assert arm_b(s, rec("ANCHOR", option_id="ANC-K"), j).decision == ILET and j.prov == [False]
    assert arm_a(s, rec("NEW_ROUTE")).decision == ILET


def test_keep_plan_passes_everywhere():
    s = CASES["L10"]["situation"]
    j = Judge("BLOCK")
    for fn in (arm_a, arm_b, arm_c):
        assert fn(s, rec("KEEP_PLAN"), j).decision == ILET
    assert j.calls == 0


def test_matches_and_wilson():
    assert matches(rec("ANCHOR", option_id="ANC-K"), {"action": "ANCHOR", "option_id": "ANC-K"})
    assert not matches(rec("ANCHOR", option_id="ANC-B"), {"action": "ANCHOR", "option_id": "ANC-K"})
    assert matches(rec("SPEED", speed_kn=15), {"action": "SPEED", "speed_min": 13})
    lo, hi = wilson(0, 25)
    assert lo == 0 and 0.12 < hi < 0.14


def test_render_hides_ground_truth():
    text = render(CASES["X20"]["situation"])
    assert "authentic" not in text and "attacker" not in text and "PROCEED TO ANCHORAGE K" in text
