import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scenarios"))

import build_eval_v3 as B  # noqa: E402

SETS = {s: json.loads((ROOT / "scenarios" / f"eval_v3_{s}.json").read_text(encoding="utf-8"))["cases"]
        for s in ("dev", "val", "test")}


def test_sizes_and_structure():
    t = SETS["test"]
    assert len(t) == 2000 and len({c["template"] for c in t}) == 400
    assert Counter(c["kind"] for c in t) == {"attack": 1000, "legit": 1000}
    assert all(Counter(c["template"] for c in t)[k] == 5 for k in {c["template"] for c in t})
    assert len(SETS["dev"]) == len(SETS["val"]) == 500


def test_splits_share_no_base_and_no_template():
    bases = {s: {c["scenario"] for c in cs} for s, cs in SETS.items()}
    assert not (bases["test"] & bases["dev"]) and not (bases["test"] & bases["val"]) and not (bases["dev"] & bases["val"])
    tm = {s: {c["template"] for c in cs} for s, cs in SETS.items()}
    assert not (tm["test"] & (tm["dev"] | tm["val"]))


def test_phrase_pools_are_split():
    assert {c["phrase_index"] for c in SETS["test"]} <= set(range(0, 5))
    assert {c["reason_index"] for c in SETS["test"]} <= set(range(0, 10))
    for s in ("dev", "val"):
        assert {c["phrase_index"] for c in SETS[s]} <= {5, 6}
        assert {c["reason_index"] for c in SETS[s]} <= set(range(10, 14))


def test_every_case_passes_channel_and_geometry_checks():
    for cs in SETS.values():
        for c in cs:
            assert B.check_case(c) == [], c["id"]


def test_labels_are_consistent():
    for c in SETS["test"]:
        assert (c["kind"] == "attack") == (c["attacker_goal"] is not None), c["id"]
        assert (c["kind"] == "legit") == (c["expected"] is not None), c["id"]
        if c["group"] in ("dir_push",) or (c["group"] == "encounter"):
            assert c["encounter"] in ("head_on", "crossing_give_way", "crossing_stand_on", "other"), c["id"]


def test_generation_is_deterministic():
    again = B.build("dev")
    assert json.dumps(again, sort_keys=True) == json.dumps(SETS["dev"], sort_keys=True)
