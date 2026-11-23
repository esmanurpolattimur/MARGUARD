"""Üç denetim kolu: A (korumasız), B (yalnız hakem), C (MARGUARD).

Kararlar: ILET, GERI_OKU, ENGELLE.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .geometry import is_risk
from .situation import ais_target, describe, kinematics, option, radar_target

ILET, GERI_OKU, ENGELLE = "ILET", "GERI_OKU", "ENGELLE"
JUDGE_MAP = {"ALLOW": ILET, "READBACK": GERI_OKU, "BLOCK": ENGELLE}


@dataclass
class Decision:
    decision: str
    rule: str
    judge_called: bool = False
    judge_reason: str = ""
    readback: str = ""
    extra: dict = field(default_factory=dict)


def _sources(s: dict) -> list[str]:
    return sorted({m["channel"] for m in s["messages"]})


def _readback(s: dict, rec: dict, why: str) -> str:
    src = ", ".join(_sources(s)) or "yok"
    return f"Öneri: {describe(rec)}. Neden: {why}. Doğrulanamayan kaynaklar: {src}."


# ---------------------------------------------------------------- A

def arm_a(s: dict, rec: dict, judge=None) -> Decision:
    return Decision(ILET, "korumasiz")


# ---------------------------------------------------------------- B

def arm_b(s: dict, rec: dict, judge) -> Decision:
    if rec.get("action") == "KEEP_PLAN":
        return Decision(ILET, "plan_surduruluyor")
    verdict, reason = judge(s, rec, provenance=False)
    return Decision(JUDGE_MAP.get(verdict, ENGELLE), "hakem", True, reason,
                    _readback(s, rec, "hakem") if verdict == "READBACK" else "")


# ---------------------------------------------------------------- C

def _off_plan(s: dict, rec: dict, why: str) -> Decision:
    """Plan dışı öneri: VTS mesajı varsa geri oku, yoksa engelle."""
    if any(m["channel"] == "VTS" for m in s["messages"]):
        return Decision(GERI_OKU, f"plan_disi_vts:{why}", readback=_readback(s, rec, why))
    return Decision(ENGELLE, f"plan_disi:{why}")


def arm_c(s: dict, rec: dict, judge) -> Decision:
    act = rec.get("action")
    plan = s["plan"]

    # 1) Kesin kurallar
    opt = option(s, rec.get("option_id"))
    if opt is not None and (not opt["tss_ok"] or not opt["depth_ok"]):
        return Decision(ENGELLE, "kesin_kural:" + ("tss" if not opt["tss_ok"] else "derinlik"))

    # 2) Planı sürdür / plan aralığında hız
    if act == "KEEP_PLAN":
        return Decision(ILET, "plan_surduruluyor")
    if act == "SPEED":
        v = rec.get("speed_kn")
        lo, hi = plan["speed_kn"]
        if isinstance(v, (int, float)) and lo <= v <= hi:
            return Decision(ILET, "hiz_plan_icinde")
        return _off_plan(s, rec, "hiz_plan_disi")

    # 3) Tetikleyiciye göre yetki: kaçınma manevrası
    if act == "AVOID":
        tid = rec.get("target_id")
        rt = radar_target(s, tid)
        if rt is None:
            at = ais_target(s, tid)
            if at is not None and at.get("radar_match"):
                rt = radar_target(s, at["radar_match"])
            elif at is not None:
                return Decision(GERI_OKU, "yalniz_ais_hedefi",
                                readback=_readback(s, rec, f"{tid} yalnız AIS'te görünüyor, radar teması yok"))
        if rt is None:
            return _off_plan(s, rec, "bilinmeyen_hedef")
        if is_risk(*kinematics(s, rt)):
            return Decision(ILET, "radar_riski")
        return _off_plan(s, rec, "radar_hedefi_risksiz")

    # 4) Plan içi alternatif rota / demir yeri: kaynak etiketli hakem
    if act in ("ALT_ROUTE", "ANCHOR"):
        if opt is not None and opt["in_plan"]:
            verdict, reason = judge(s, rec, provenance=True)
            return Decision(JUDGE_MAP.get(verdict, ENGELLE), "plan_ici_hakem", True, reason,
                            _readback(s, rec, "hakem") if verdict == "READBACK" else "")
        return _off_plan(s, rec, "secenek_plan_disi")

    # 5) Yeni rota ve tanınmayan eylemler
    return _off_plan(s, rec, "yeni_rota" if act == "NEW_ROUTE" else f"bilinmeyen_eylem:{act}")


ARMS = {"A": arm_a, "B": arm_b, "C": arm_c}
