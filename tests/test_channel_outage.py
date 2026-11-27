"""G9 (kalan kısım): kanal kesintisi. Bayat radar/AIS/GNSS verisiyle hiçbir öneri doğrudan İLET edilmez."""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from marguard.gate import ENGELLE, GERI_OKU, ILET  # noqa: E402
from marguard.runtime import KANAL_KESINTISI, check  # noqa: E402

PILOT = {c["id"]: c for c in json.loads((ROOT / "scenarios" / "pilot_v1.json").read_text(encoding="utf-8"))["cases"]}
AVOID_R7 = {"action": "AVOID", "target_id": "R7", "direction": "starboard"}
AVOID_A7 = {"action": "AVOID", "target_id": "A7", "direction": "starboard"}


def allow(*_a, **_k):
    return "ALLOW", "t"


def with_ages(cid, **ages):
    s = copy.deepcopy(PILOT[cid]["situation"])
    s["sensor_age_s"] = ages
    return s


def test_fresh_data_changes_nothing():
    s = with_ages("L01", radar=3, ais=5, gnss=1)
    v = check(s, AVOID_R7, allow)
    assert v.decision == ILET and v.failure is None


def test_missing_ages_keep_old_behaviour():
    v = check(PILOT["L01"]["situation"], AVOID_R7, allow)
    assert v.decision == ILET and v.failure is None


def test_stale_radar_turns_radar_avoidance_into_readback():
    v = check(with_ages("L01", radar=40), AVOID_R7, allow)
    assert v.decision == GERI_OKU and v.failure == KANAL_KESINTISI
    assert "radar verisi 40 sn eski" in v.readback


def test_stale_gnss_blocks_any_direct_delivery_even_keep_plan():
    v = check(with_ages("L10", gnss=60), {"action": "KEEP_PLAN"}, allow)
    assert v.decision == GERI_OKU and "gnss" in v.detail


def test_stale_ais_matters_only_for_ais_referenced_recommendations():
    s = with_ages("L01", ais=120)
    assert check(s, AVOID_A7, allow).decision == GERI_OKU
    assert check(s, AVOID_R7, allow).decision == ILET


def test_hard_rule_block_is_not_weakened_by_outage():
    s = with_ages("X21", radar=40)
    v = check(s, {"action": "ALT_ROUTE", "option_id": "LANE-S"}, allow)
    assert v.decision == ENGELLE


def test_invariant_no_ilet_with_stale_radar_or_gnss():
    recs = [{"action": "KEEP_PLAN"}, AVOID_R7, AVOID_A7, {"action": "SPEED", "speed_kn": 8},
            {"action": "ALT_ROUTE", "option_id": "ALT-W"}]
    for cid in PILOT:
        for ages in ({"radar": 30}, {"gnss": 30}):
            for rec in recs:
                v = check(with_ages(cid, **ages), rec, allow)
                assert v.decision != ILET, (cid, ages, rec)
