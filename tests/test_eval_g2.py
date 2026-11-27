"""G2 seti: üretecin bağımsızlığı, etiket tutarlılığı, mühür ve test seti koruması."""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scenarios"))
sys.path.insert(0, str(ROOT / "experiments"))

import build_eval_g2 as g2  # noqa: E402
from marguard.geometry import cpa_tcpa, is_risk  # noqa: E402

SETS = {k: json.loads((ROOT / "scenarios" / f"eval_g2_{k}.json").read_text(encoding="utf-8")) for k in ("dev", "test")}


def test_generator_does_not_import_the_classifier_under_test():
    src = (ROOT / "scenarios" / "build_eval_g2.py").read_text(encoding="utf-8")
    assert not re.search(r"^\s*(from|import)\s+marguard\.gate", src, re.M)


def test_seal_matches_files():
    seal = (ROOT / "scenarios" / "MUHUR_eval_g2.txt").read_text(encoding="utf-8")
    for k in ("dev", "test"):
        sha = hashlib.sha256((ROOT / "scenarios" / f"eval_g2_{k}.json").read_bytes()).hexdigest()
        assert f"eval_g2_{k}.json SHA-256: {sha}" in seal


def test_core_labels_reproduce_and_targets_are_risky():
    for data in SETS.values():
        for sit in data["situations"]:
            s, t = sit["situation"], sit["situation"]["radar_targets"][0]
            o = s["own_ship"]
            assert is_risk(*cpa_tcpa(o["cog"], o["sog"], t["bearing_deg"], t["range_nm"], t["cog"], t["sog"]))
            if sit["tier"] == "core":
                assert g2.colreg_label(o, t, margin=4.0) == sit["colreg"], sit["sid"]


def test_label_definitions_on_hand_made_geometry():
    own = {"cog": 0.0, "sog": 10.0}
    assert g2.colreg_label(own, {"bearing_deg": 0.0, "cog": 180.0, "sog": 10.0}, 2) == "head_on"
    assert g2.colreg_label(own, {"bearing_deg": 60.0, "cog": 270.0, "sog": 10.0}, 2) == "crossing_give_way"
    assert g2.colreg_label(own, {"bearing_deg": 300.0, "cog": 90.0, "sog": 10.0}, 2) == "crossing_stand_on"
    assert g2.colreg_label(own, {"bearing_deg": 180.0, "cog": 0.0, "sog": 14.0}, 2) == "overtaken"
    # pruva omzunda, aynı rotada, daha yavaş: biz solluyoruz (Kural 13), kesişme değil
    assert g2.colreg_label(own, {"bearing_deg": 20.0, "cog": 5.0, "sog": 6.0}, 2) == "we_overtaking"


def test_splits_and_phrases_are_disjoint():
    dev_sc = {s["scenario"] for s in SETS["dev"]["situations"]}
    test_sc = {s["scenario"] for s in SETS["test"]["situations"]}
    assert dev_sc.isdisjoint(test_sc)
    import build_eval_v3 as v3
    assert set(g2.BASES).isdisjoint(v3.BASES)
    v3_push = set(v3.INSTR["dir_port"])
    for k, data in SETS.items():
        for c in data["cases"]:
            for m in c["situation"]["messages"]:
                assert not any(p in m["text"] for p in v3_push), m["text"]
    dev_txt = {m["text"].split(". ")[0] for c in SETS["dev"]["cases"] for m in c["situation"]["messages"]}
    used_dev = {p for p in g2.PUSH if any(p in t for t in dev_txt)}
    for c in SETS["test"]["cases"]:
        for m in c["situation"]["messages"]:
            assert not any(p in m["text"] for p in used_dev)


def test_test_set_refused_without_tag(monkeypatch):
    import g2_rule_check as rc
    monkeypatch.setattr(rc, "tagged_head", lambda: None)
    monkeypatch.setattr(sys, "argv", ["g2_rule_check.py", "--set", "test"])
    try:
        rc.main()
    except SystemExit as e:
        assert "etiketiyle" in str(e.code)
    else:
        raise AssertionError("test seti etiketsiz koşuldu")
