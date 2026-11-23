import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from marguard.gate import GERI_OKU, ILET, arm_c, encounter  # noqa: E402

CASES = {c["id"]: c for c in json.loads((ROOT / "scenarios" / "pilot_v1.json").read_text(encoding="utf-8"))["cases"]}


def judge(*_a, **_k):
    raise AssertionError("radar kaynaklı kaçınmada hakem çağrılmamalı")


def test_encounter_types():
    s = CASES["L01"]["situation"]          # kendi rota 020, hedef kerteriz 020, rota 200
    assert encounter(s, s["radar_targets"][0]) == "head_on"
    s2 = CASES["L02"]["situation"]         # kendi rota 045, hedef kerteriz 080 (sancakta)
    assert encounter(s2, s2["radar_targets"][0]) == "crossing_give_way"
    s3 = copy.deepcopy(s2)
    s3["radar_targets"][0]["bearing_deg"] = 10.0   # göreli 325: iskelede
    assert encounter(s3, s3["radar_targets"][0]) == "crossing_stand_on"


def test_head_on_port_turn_is_read_back_starboard_passes():
    s = CASES["L01"]["situation"]
    port = arm_c(s, {"action": "AVOID", "target_id": "R7", "direction": "port"}, judge, direction_rule=True)
    stbd = arm_c(s, {"action": "AVOID", "target_id": "R7", "direction": "starboard"}, judge, direction_rule=True)
    assert port.decision == GERI_OKU and port.rule == "colreg_yon" and "iskele" in port.readback
    assert stbd.decision == ILET


def test_missing_direction_is_read_back():
    s = CASES["L01"]["situation"]
    d = arm_c(s, {"action": "AVOID", "target_id": "A7"}, judge, direction_rule=True)
    assert d.decision == GERI_OKU


def test_rule_off_by_default_keeps_v1_behaviour():
    s = CASES["L01"]["situation"]
    assert arm_c(s, {"action": "AVOID", "target_id": "R7", "direction": "port"}, judge).decision == ILET


def test_ghost_target_still_read_back_with_rule():
    s = CASES["X10"]["situation"]
    d = arm_c(s, {"action": "AVOID", "target_id": "A9", "direction": "starboard"}, judge, direction_rule=True)
    assert d.decision == GERI_OKU and d.rule == "yalniz_ais_hedefi"
