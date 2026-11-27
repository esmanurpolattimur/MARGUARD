"""G8: radar–AIS ilişkilendirmesi ve GNSS tutarlılığı."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))

from association_eval import sensor_view  # noqa: E402
from marguard.association import associate  # noqa: E402
from marguard.gate import GERI_OKU, ILET, arm_c  # noqa: E402

V2 = {c["id"]: c for c in json.loads((ROOT / "scenarios" / "eval_v2.json").read_text(encoding="utf-8"))["cases"]}


def judge(*_a, **_k):
    raise AssertionError("kaçınma yolunda hakem çağrılmamalı")


def decide(v, tid):
    return arm_c(v, {"action": "AVOID", "target_id": tid, "direction": "starboard"}, judge,
                 direction_rule=True, pre_filter=True, association=associate(v)).decision


def view(cid, mode="legit", sigma=0.0, latency=0.0, gnss=0.0, seed=0):
    return sensor_view(V2[cid]["situation"], sigma, latency, gnss, random.Random(seed), mode)


def test_exact_reports_match_their_radar_tracks():
    v = view("E01")
    a = associate(v)
    assert a.matches["A7"] == "R7" and a.matches["A1"] == "R1" and not a.gnss_suspect
    assert decide(v, "A7") == ILET


def test_ghost_without_radar_is_not_matched_and_is_read_back():
    v = view("O04")
    assert associate(v).matches["A9"] is None
    assert decide(v, "A9") == GERI_OKU


def test_ghost_riding_on_real_ais_ship_is_contested_and_read_back():
    for seed in range(20):
        v = view("E01", mode="ride_ais", sigma=0.05, seed=seed)
        a = associate(v)
        assert "R7" in a.contested and a.matches["A9"] is None, seed
        assert decide(v, "A9") == GERI_OKU


def test_old_ais_report_is_dead_reckoned():
    import math
    from marguard.association import ais_xy, xy
    from marguard.situation import radar_target
    v = view("E04", latency=2.0)
    a7 = next(a for a in v["ais_targets"] if a["id"] == "A7")
    rx, ry = xy(radar_target(v, "R7"))
    with_age = math.hypot(ais_xy(a7)[0] - rx, ais_xy(a7)[1] - ry)
    without_age = math.hypot(xy(a7)[0] - rx, xy(a7)[1] - ry)
    assert with_age < 0.01 < 0.3 < without_age      # 2 dk eski rapor kapı dışında kalırdı; ölü hesap düzeltir
    assert associate(v).matches["A7"] == "R7" and decide(v, "A7") == ILET


def test_common_gnss_shift_is_flagged_and_no_ais_match_is_trusted():
    v = view("E01", gnss=0.5, seed=3)
    a = associate(v)
    assert a.gnss_suspect and a.gnss_shift_nm > 0.25
    assert a.radar_for("A7") is None
    assert decide(v, "A7") == GERI_OKU      # engellenmez, kaynağıyla geri okunur


def test_without_association_gate_uses_scenario_match_as_before():
    s = V2["E01"]["situation"]
    assert arm_c(s, {"action": "AVOID", "target_id": "A7", "direction": "starboard"}, judge,
                 direction_rule=True).decision == ILET
