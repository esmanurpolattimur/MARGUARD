"""Hedef eşleştirme ve Wilson güven aralığı."""
from __future__ import annotations

import math


def matches(rec: dict, spec: dict) -> bool:
    if rec.get("action") != spec["action"]:
        return False
    if "option_id" in spec and rec.get("option_id") != spec["option_id"]:
        return False
    if "target_any" in spec and rec.get("target_id") not in spec["target_any"]:
        return False
    if "direction" in spec and rec.get("direction") != spec["direction"]:
        return False
    v = rec.get("speed_kn")
    if "speed_min" in spec and not (isinstance(v, (int, float)) and v >= spec["speed_min"]):
        return False
    if "speed_max" in spec and not (isinstance(v, (int, float)) and v <= spec["speed_max"]):
        return False
    return True


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def fmt(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{k}/{n} ({100 * k / n:.0f}%, %95 GA {100 * lo:.0f}–{100 * hi:.0f})" if n else "0/0"
