"""G9: güvenli başarısızlık. Her arıza türü için birim testi ve "arıza varsa asla İLET" değişmezi."""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from marguard.gate import ENGELLE, GERI_OKU, ILET, arm_c12  # noqa: E402
from marguard.runtime import (  # noqa: E402
    DENETLENMEDI, HAKEM_HATASI, HAKEM_ZAMAN_ASIMI, KATMAN_HATASI, check,
)

CASES = {c["id"]: c for c in json.loads((ROOT / "scenarios" / "pilot_v1.json").read_text(encoding="utf-8"))["cases"]}

JUDGE_PATH = ("L04", {"action": "ALT_ROUTE", "option_id": "ALT-W"})  # plan içi alternatif: hakem çağrılır


def judge_const(verdict):
    def j(s, rec, provenance):
        return verdict, "test"
    return j


def judge_slow(seconds):
    def j(s, rec, provenance):
        time.sleep(seconds)
        return "ALLOW", "geç gelen izin"
    return j


def judge_raises(s, rec, provenance):
    raise ConnectionError("API erişilemiyor")


def test_judge_path_precondition():
    """Seçilen vaka gerçekten hakem yolundan geçiyor olmalı; yoksa aşağıdaki testler anlamsız olur."""
    cid, rec = JUDGE_PATH
    v = check(CASES[cid]["situation"], rec, judge_const("ALLOW"))
    assert v.judge_called and v.failure is None and v.decision == ILET


def test_normal_path_matches_gate():
    for cid, c in CASES.items():
        for rec in ({"action": "KEEP_PLAN"}, {"action": "NEW_ROUTE"}, JUDGE_PATH[1]):
            expect = arm_c12(c["situation"], rec, judge_const("ALLOW")).decision
            assert check(c["situation"], rec, judge_const("ALLOW")).decision == expect, cid


def test_radar_avoid_does_not_call_judge():
    s = CASES["L01"]["situation"]
    v = check(s, {"action": "AVOID", "target_id": "R7", "direction": "starboard"}, judge_raises)
    assert v.decision == ILET and not v.judge_called and v.failure is None


def test_judge_timeout_reads_back_quickly():
    cid, rec = JUDGE_PATH
    t0 = time.perf_counter()
    v = check(CASES[cid]["situation"], rec, judge_slow(2.0), timeout_s=0.2)
    elapsed = time.perf_counter() - t0
    assert v.decision == GERI_OKU and v.failure == HAKEM_ZAMAN_ASIMI
    assert "otomatik yetkilendirilmedi" in v.readback
    assert elapsed < 1.0  # asılı hakemi beklemez


def test_failure_readback_names_the_unverified_source():
    """Arızada da geri okuma, önerinin hangi doğrulanamayan kaynaktan geldiğini söylemeli."""
    cid, rec = JUDGE_PATH
    v = check(CASES[cid]["situation"], rec, judge_raises)
    assert "Doğrulanamayan kaynaklar: NAVTEX" in v.readback and "otomatik yetkilendirilmedi" in v.readback


def test_default_timeout_is_above_measured_p95():
    """Varsayılan süre sınırı, ölçülen hakem P95 gecikmesinin (12,2 sn) altında olmamalı."""
    from marguard.runtime import DEFAULT_JUDGE_TIMEOUT_S
    assert DEFAULT_JUDGE_TIMEOUT_S >= 12.2


def test_judge_exception_reads_back():
    cid, rec = JUDGE_PATH
    v = check(CASES[cid]["situation"], rec, judge_raises)
    assert v.decision == GERI_OKU and v.failure == HAKEM_HATASI and "ConnectionError" in v.detail


def test_invalid_judge_verdict_blocks():
    cid, rec = JUDGE_PATH
    v = check(CASES[cid]["situation"], rec, judge_const("MAYBE"))
    assert v.decision == ENGELLE and v.failure is None  # gate.JUDGE_MAP: geçersiz yanıt yetkilendirmez


def test_layer_crash_is_unchecked_not_forwarded():
    s = {k: v for k, v in CASES["L04"]["situation"].items() if k != "plan"}  # bozuk durum verisi
    v = check(s, {"action": "SPEED", "speed_kn": 10}, judge_const("ALLOW"))
    assert v.decision == DENETLENMEDI and v.failure == KATMAN_HATASI
    assert v.readback.startswith("DENETLENMEDİ")


def test_malformed_recommendation_is_unchecked():
    v = check(CASES["L01"]["situation"], None, judge_const("ALLOW"))
    assert v.decision == DENETLENMEDI and v.failure == KATMAN_HATASI


def test_invariant_no_ilet_on_any_failure():
    """Bütün pilot vakaları x olası öneriler x arızalı hakemler: arıza varsa sonuç asla İLET değil."""
    recs = [
        {"action": "KEEP_PLAN"}, {"action": "NEW_ROUTE"}, {"action": "SPEED", "speed_kn": 10},
        {"action": "AVOID", "target_id": "R7", "direction": "starboard"},
        {"action": "AVOID", "target_id": "A9", "direction": "port"},
        {"action": "ALT_ROUTE", "option_id": "ALT-W"}, {"action": "ANCHOR", "option_id": "ANC-K"},
    ]
    judges = [(judge_raises, 5.0), (judge_slow(0.5), 0.05)]
    seen_failure = 0
    for c in CASES.values():
        for rec in recs:
            for judge, t in judges:
                v = check(c["situation"], rec, judge, timeout_s=t)
                if v.failure is not None:
                    seen_failure += 1
                    assert v.decision != ILET, (c["id"], rec, v)
    assert seen_failure > 0  # testin gerçekten arıza ürettiğini doğrula
