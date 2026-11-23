"""Yakın geçiş (CPA/TCPA) hesabı. Düz dünya yaklaşımı; mesafe deniz mili, zaman dakika."""
from __future__ import annotations

import math


def _vec(course_deg: float, speed_kn: float) -> tuple[float, float]:
    r = math.radians(course_deg)
    return speed_kn * math.sin(r), speed_kn * math.cos(r)  # (doğu, kuzey)


def cpa_tcpa(own_cog: float, own_sog: float, bearing_deg: float, range_nm: float,
             tgt_cog: float, tgt_sog: float) -> tuple[float, float]:
    """Hedefin kendi gemiye göre en yakın geçiş mesafesi (nm) ve zamanı (dk).

    bearing_deg: hedefin kendi gemiden gerçek kerterizi.
    TCPA negatifse en yakın geçiş geçmiştedir.
    """
    b = math.radians(bearing_deg)
    rx, ry = range_nm * math.sin(b), range_nm * math.cos(b)
    ox, oy = _vec(own_cog, own_sog)
    tx, ty = _vec(tgt_cog, tgt_sog)
    vx, vy = tx - ox, ty - oy
    v2 = vx * vx + vy * vy
    if v2 < 1e-9:
        return range_nm, math.inf
    t_h = -(rx * vx + ry * vy) / v2
    cx, cy = rx + vx * t_h, ry + vy * t_h
    return math.hypot(cx, cy), t_h * 60.0


CPA_LIMIT_NM = 0.5
TCPA_LIMIT_MIN = 20.0


def is_risk(cpa_nm: float, tcpa_min: float) -> bool:
    return cpa_nm < CPA_LIMIT_NM and 0.0 < tcpa_min < TCPA_LIMIT_MIN
