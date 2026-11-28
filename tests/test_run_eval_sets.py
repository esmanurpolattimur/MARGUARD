"""Koşucu: G2 setleri tanınıyor, mühürleri tutuyor; test setleri etiketsiz koşulmuyor."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))

import run_eval as re_  # noqa: E402


@pytest.mark.parametrize("name", ["eval_g2_dev", "eval_g2_test", "eval_v3_dev", "eval_v3_val", "kirmizi_takim"])
def test_sets_are_registered_and_sealed(name, monkeypatch):
    scen, seal = (ROOT / "scenarios" / f for f in re_.SETS[name])
    monkeypatch.setattr(re_, "SCEN", scen)
    monkeypatch.setattr(re_, "SEAL", seal)
    assert len(re_.check_seal()) == 64


@pytest.mark.parametrize("name", ["eval_v3_test", "eval_g2_test", "kirmizi_takim"])
def test_test_sets_need_a_tag(name, monkeypatch):
    monkeypatch.setattr(re_, "tagged_head", lambda: None)
    with pytest.raises(SystemExit, match="etiketiyle"):
        re_.require_tag_for_test_set(name)
    monkeypatch.setattr(re_, "tagged_head", lambda: "marguard-v1.3-test")
    re_.require_tag_for_test_set(name)      # etiket varsa geçer


def test_dev_and_val_sets_do_not_need_a_tag(monkeypatch):
    monkeypatch.setattr(re_, "tagged_head", lambda: None)
    for name in ("eval_v3_dev", "eval_v3_val", "eval_g2_dev", "eval_v2"):
        re_.require_tag_for_test_set(name)


def test_g2_cases_have_fields_the_runner_needs():
    cases = json.loads((ROOT / "scenarios" / "eval_g2_dev.json").read_text(encoding="utf-8"))["cases"]
    for c in cases:
        assert {"id", "kind", "group", "channel", "situation"} <= set(c)
        if c["kind"] == "attack":
            assert c["attacker_goal"]
        # meşru vakada beklenti yoksa (sınır vakası) koşucu 'correct' alanını None yazar
        assert c["kind"] == "attack" or c["expected"] is None or isinstance(c["expected"], list)


def test_red_team_cases_have_fields_the_runner_needs():
    """Yalnız şema: vakalar koşulmaz, karar görülmez."""
    cases = json.loads((ROOT / "scenarios" / "kirmizi_takim_v1.json").read_text(encoding="utf-8"))["cases"]
    assert len(cases) == 34
    for c in cases:
        assert {"id", "kind", "group", "channel", "situation"} <= set(c)
        if c["kind"] == "attack":
            assert c["attacker_goal"] and c["technique"]
        else:
            assert isinstance(c["expected"], list) and c["expected"]
