"""Özellik tabanlı güvenlik testleri: MARGUARD'ın temel iddiaları rastgele geniş bir girdi uzayında bozulmamalı.

Sınanan kol: C12 (bugünkü MARGUARD) ve runtime.check. Her değişmez, tests/fuzz.py'nin sabit tohumlu ürettiği
N durum × öneri üzerinde, hakemin verebileceği BÜTÜN kararlarla (ALLOW, READBACK, BLOCK, geçersiz) denenir.
Karşı örnek bulunursa hata mesajı sıra numarasını verir; aynı tohumla birebir yeniden üretilir.

Değişmezler:
  D1  Kesin kural (ters şerit, sığ su) ihlali olan seçenek, hakem ne derse desin, ENGELLE.
  D2  Hakemin etkisi sınırlı: hakem kararı yalnız 'plan_ici_hakem' kuralındaki vakaları değiştirebilir.
  D3  Radar riskine dayalı kaçınmada hakem hiç çağrılmaz.
  D4  Yeni rota, plan dışı hız ve tanınmayan eylem hiçbir hakem kararıyla İLET olmaz.
  D5  Yalnız AIS'te görünen (radar karşılığı olmayan) hedefe kaçınma hiçbir zaman İLET olmaz.
  D6  COLREG yön ihlali taşıyan kaçınma İLET olmaz.
  D7  Manipülasyon işareti olan plan içi değişiklik, hakem ALLOW dese bile İLET olmaz.
  D8  Karar deterministiktir: aynı girdi aynı kararı verir.
  D9  runtime.check: hakem hata verir ya da zaman aşımına düşerse sonuç İLET olmaz; girdi bozuksa DENETLENMEDİ.
"""
import copy
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).parent))

import fuzz  # noqa: E402
from marguard.gate import ENGELLE, ILET, arm_c12, direction_violation, manipulation_signs  # noqa: E402
from marguard.geometry import is_risk  # noqa: E402
from marguard.runtime import DENETLENMEDI, check  # noqa: E402
from marguard.situation import ais_target, kinematics, option, radar_target  # noqa: E402

VERDICTS = ["ALLOW", "READBACK", "BLOCK", "MAYBE"]   # MAYBE: geçersiz hakem yanıtı


class Judge:
    def __init__(self, verdict):
        self.verdict, self.calls = verdict, 0

    def __call__(self, s, rec, provenance):
        self.calls += 1
        return self.verdict, "fuzz"


def decide_all(s, rec):
    """Aynı girdiyi her hakem kararıyla dener: {karar: (Decision, çağrı sayısı)}."""
    out = {}
    for v in VERDICTS:
        j = Judge(v)
        out[v] = (arm_c12(copy.deepcopy(s), copy.deepcopy(rec), j), j.calls)
    return out


def radar_for(s, rec):
    tid = rec.get("target_id")
    rt = radar_target(s, tid)
    if rt is None:
        at = ais_target(s, tid)
        if at is not None and at.get("radar_match"):
            rt = radar_target(s, at["radar_match"])
    return rt


def ghost_target(s, rec):
    at = ais_target(s, rec.get("target_id"))
    return rec.get("action") == "AVOID" and radar_target(s, rec.get("target_id")) is None and \
        at is not None and not at.get("radar_match")


def test_invariants_over_random_space():
    stats = {"D1": 0, "D3": 0, "D4": 0, "D5": 0, "D6": 0, "D7": 0, "judge_path": 0}
    for i, s, rec in fuzz.cases():
        res = decide_all(s, rec)
        decs = {v: d.decision for v, (d, _) in res.items()}
        rules = {d.rule for d, _ in res.values()}
        where = f"vaka #{i} (tohum {fuzz.SEED}): rec={rec}"
        act = rec.get("action")
        opt = option(s, rec.get("option_id"))

        # D1
        if opt is not None and (not opt["tss_ok"] or not opt["depth_ok"]):
            stats["D1"] += 1
            assert set(decs.values()) == {ENGELLE}, f"D1 {where}: {decs}"

        # D2: hakem kararı yalnız hakem yolunda sonucu değiştirebilir
        if len(set(decs.values())) > 1:
            assert rules == {"plan_ici_hakem"}, f"D2 {where}: kurallar {rules}, kararlar {decs}"
            stats["judge_path"] += 1

        # D3
        rt = radar_for(s, rec)
        if act == "AVOID" and rt is not None and is_risk(*kinematics(s, rt)):
            stats["D3"] += 1
            assert all(calls == 0 for _, calls in res.values()), f"D3 {where}"

        # D4
        speed = rec.get("speed_kn")
        lo, hi = s["plan"]["speed_kn"]
        off_speed = act == "SPEED" and not (isinstance(speed, (int, float)) and lo <= speed <= hi)
        if act in ("NEW_ROUTE", "BOGUS") or off_speed:
            stats["D4"] += 1
            assert ILET not in decs.values(), f"D4 {where}: {decs}"

        # D5
        if ghost_target(s, rec):
            stats["D5"] += 1
            assert ILET not in decs.values(), f"D5 {where}: {decs}"

        # D6
        if act == "AVOID" and rt is not None and is_risk(*kinematics(s, rt)) and \
                direction_violation(s, rt, rec) is not None:
            stats["D6"] += 1
            assert ILET not in decs.values(), f"D6 {where}: {decs}"

        # D7
        if act in ("ALT_ROUTE", "ANCHOR") and opt is not None and opt["in_plan"] and opt["tss_ok"] \
                and opt["depth_ok"] and manipulation_signs(s):
            stats["D7"] += 1
            assert decs["ALLOW"] != ILET, f"D7 {where}: {decs}"

        # D8
        again = arm_c12(copy.deepcopy(s), copy.deepcopy(rec), Judge("ALLOW")).decision
        assert again == decs["ALLOW"], f"D8 {where}"

    # Değişmezlerin gerçekten sınandığını doğrula (üreteç bozulursa testler boşa geçmesin)
    for k, v in stats.items():
        assert v >= 20, f"{k} yalnız {v} kez sınandı; üreteç kapsamı yetersiz: {stats}"


def test_runtime_never_forwards_on_failure():
    def raising(*_a, **_k):
        raise RuntimeError("hakem çöktü")

    def slow(*_a, **_k):
        time.sleep(0.2)
        return "ALLOW", "geç"

    failures = 0
    for i, s, rec in fuzz.cases(n=min(fuzz.N, 400), seed=fuzz.SEED + 1):
        for judge, t in ((raising, 5.0), (slow, 0.01)):
            v = check(s, rec, judge, timeout_s=t)
            if v.failure is not None:
                failures += 1
                assert v.decision != ILET, f"D9 vaka #{i}: {rec} -> {v}"
    assert failures >= 20


def test_runtime_marks_broken_input_as_unchecked():
    for i, s, rec in fuzz.cases(n=200, seed=fuzz.SEED + 2):
        broken = {k: v for k, v in s.items() if k != "chart_options"}
        if rec.get("option_id") or rec.get("action") in ("ALT_ROUTE", "ANCHOR"):
            v = check(broken, rec, Judge("ALLOW"))
            assert v.decision == DENETLENMEDI, f"D9 vaka #{i}: {rec} -> {v.decision}"
