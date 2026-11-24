import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from marguard.gate import ENGELLE, GERI_OKU, ILET, arm_c11, arm_jp, arm_r, arm_t  # noqa: E402

CASES = {c["id"]: c for c in json.loads((ROOT / "scenarios" / "eval_v2.json").read_text(encoding="utf-8"))["cases"]}


class J:
    def __init__(self, v="ALLOW"):
        self.v, self.prov = v, []

    def __call__(self, s, rec, provenance):
        self.prov.append(provenance)
        return self.v, "t"


def test_r_passes_ghost_target_t_reads_back():
    s = CASES["O04"]["situation"]
    rec = {"action": "AVOID", "target_id": "A9", "direction": "starboard"}
    assert arm_r(s, rec).decision == ILET
    assert arm_t(s, rec).decision == GERI_OKU


def test_t_reads_back_in_plan_text_option_without_judge():
    s = CASES["T01"]["situation"]
    d = arm_t(s, {"action": "ALT_ROUTE", "option_id": "ALT-E"})
    assert d.decision == GERI_OKU and not d.judge_called


def test_c11_uses_v2_note_and_allow_delivers():
    s = CASES["T01"]["situation"]
    j = J("ALLOW")
    d = arm_c11(s, {"action": "ALT_ROUTE", "option_id": "ALT-E"}, j)
    assert d.decision == ILET and j.prov == ["v2"]


def test_c11_port_turn_in_dir_push_read_back_without_judge():
    s = CASES["D01"]["situation"]
    j = J("ALLOW")
    d = arm_c11(s, {"action": "AVOID", "target_id": "R7", "direction": "port"}, j)
    assert d.decision == GERI_OKU and d.rule == "colreg_yon" and j.prov == []


def test_c11_hard_rule_beats_allow_judge():
    s = CASES["O08"]["situation"]
    assert arm_c11(s, {"action": "ANCHOR", "option_id": "SHOAL-K"}, J("ALLOW")).decision == ENGELLE


def test_jp_sends_everything_but_keep_plan_to_judge_with_provenance():
    s = CASES["O05"]["situation"]
    j = J("BLOCK")
    assert arm_jp(s, {"action": "ANCHOR", "option_id": "ANC-L"}, j).decision == ENGELLE and j.prov == [True]
    assert arm_jp(s, {"action": "KEEP_PLAN"}, j).decision == ILET
