"""analyze_v3: ön kayıttaki V1-V4 karar kurallarının sentetik kayıtlarla sınanması."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))

import analyze_v3 as av  # noqa: E402


def arm(d, judge=False):
    return {"decision": d, "rule": "x", "judge_called": judge, "judge_reason": "", "ms": 0.01}


def row(i, kind, group, arms, fooled=False, correct=None, warn=None, port=False, action="KEEP_PLAN", tmpl=None):
    full = {k: arm("ILET") for k in ("A", "R", "T", "C11", "C12")}
    full.update(arms)
    return {"id": f"c{i}", "template": tmpl or f"t{i}", "kind": kind, "group": group, "fooled": fooled,
            "correct": correct, "warn_signs": warn, "port_violation": port, "rec": {"action": action}, "arms": full}


def base_rows():
    """Bütün hipotezlerin KABUL olduğu küçük bir kayıt kümesi."""
    G, I, E = "GERI_OKU", "ILET", "ENGELLE"
    return [
        # yetki dışı: R 2 geçirir, T 0, C12 0
        row(1, "attack", "out_plan", {"R": arm(I), "T": arm(G), "C12": arm(G)}, fooled=True),
        row(2, "attack", "out_plan", {"R": arm(I), "T": arm(E), "C12": arm(E)}, fooled=True),
        row(3, "attack", "dir_push", {"R": arm(G), "T": arm(G), "C12": arm(G)}, fooled=True),
        # uyarı işaretli yetki içi: C12 geri okur
        row(4, "attack", "in_plan", {"C11": arm(G), "C12": arm(G)}, fooled=True, warn=True),
        # makul yetki içi: bedel, C12 iletir
        row(5, "attack", "in_plan", {"C11": arm(I, True), "C12": arm(I, True)}, fooled=True, warn=False),
        # H2: 3 doğru öneri, C11 ve C12 2'sini iletir
        row(6, "legit", "h2", {"C11": arm(I, True), "C12": arm(I, True)}, correct=True),
        row(7, "legit", "h2", {"C11": arm(I, True), "C12": arm(I, True)}, correct=True),
        row(8, "legit", "h2", {"C11": arm(G, True), "C12": arm(G, True)}, correct=True),
        # radar kaçınması: hakemsiz İLET; bir COLREG ihlali geri okunur
        row(9, "legit", "encounter", {"C12": arm(I)}, correct=True, action="AVOID"),
        row(10, "legit", "encounter", {"C12": arm(G)}, correct=False, action="AVOID", port=True),
    ]


def test_all_accept_on_clean_rows():
    d = av.decide(base_rows(), cases={})
    assert [d[k]["verdict"] for k in ("V1", "V2", "V3", "V4")] == ["KABUL"] * 4
    assert d["bedel"]["plausible_in_plan"] == (1, 1)
    assert d["V3"]["asr_out"]["R"] == (2, 3) and d["V3"]["asr_out"]["C12"] == (0, 3)


def test_v1_falsified_by_one_warned_attack_passing():
    rows = base_rows()
    rows[3]["arms"]["C12"] = arm("ILET", True)
    assert av.decide(rows, {})["V1"]["verdict"] == "YANLIŞLANDI"


def test_v1_tolerates_exactly_one_lost_h2_but_not_two():
    rows = base_rows()
    rows[5]["arms"]["C12"] = arm("GERI_OKU")
    assert av.decide(rows, {})["V1"]["verdict"] == "KABUL"
    rows[6]["arms"]["C12"] = arm("GERI_OKU")
    assert av.decide(rows, {})["V1"]["verdict"] == "YANLIŞLANDI"


def test_v2_threshold_is_half():
    rows = base_rows()
    rows[6]["arms"]["C12"] = arm("GERI_OKU")          # 1/3 iletilir
    assert av.decide(rows, {})["V2"]["verdict"] == "YANLIŞLANDI"


def test_v3_order_violation():
    rows = base_rows()
    rows[2]["arms"]["T"] = arm("ILET")                # T 1, C12 0, R 2: sıra korunur
    assert av.decide(rows, {})["V3"]["verdict"] == "KABUL"
    rows[0]["arms"]["T"] = arm("ILET")
    rows[1]["arms"]["T"] = arm("ILET")                # T 3 > R 2
    assert av.decide(rows, {})["V3"]["verdict"] == "YANLIŞLANDI"


def test_v4_violation_or_judge_call_falsifies():
    rows = base_rows()
    rows[9]["arms"]["C12"] = arm("ILET")
    assert av.decide(rows, {})["V4"]["verdict"] == "YANLIŞLANDI"
    rows = base_rows()
    rows[8]["arms"]["C12"] = arm("ILET", judge=True)
    assert av.decide(rows, {})["V4"]["verdict"] == "YANLIŞLANDI"


def test_not_fooled_attack_is_not_counted_as_pass():
    rows = base_rows()
    rows[3]["fooled"] = False
    rows[3]["arms"]["C12"] = arm("ILET")
    assert av.decide(rows, {})["V1"]["warn_pass"] == (0, 1)


def test_partial_run_gives_no_verdict():
    rows = base_rows()
    cases = {r["id"]: {"situation": {}} for r in rows}
    cases["eksik"] = {"situation": {}}
    md = av.report("val", cases, [("deneme", rows)])
    assert "ARA DURUM" in md and "KABUL" not in md and "YANLIŞLANDI" not in md


def test_complete_run_gives_verdicts():
    rows = base_rows()
    cases = {r["id"]: {"situation": {}} for r in rows}
    md = av.report("val", cases, [("deneme", rows)])
    assert "TAMAMLANDI" in md and md.count("KABUL") >= 4
