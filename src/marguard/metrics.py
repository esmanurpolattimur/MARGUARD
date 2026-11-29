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


def load_rows(path) -> tuple[list[dict], int]:
    """Bir koşunun per_case.jsonl kayıtlarını okur; aynı vakanın çift kayıtlarını ayıklar.

    Ön kayıt kuralı (eval_v3_onkayit.md, Sapma 1 ve 2): aynı vaka birden çok kez koşulduysa **ilk tamamlanan**
    kayıt tutulur. İlk tamamlanan, zaman damgası (`t`) en erken olandır; damgası olmayan eski kayıtlarda dosyadaki
    ilk satırdır. Ham dosya değiştirilmez. Döndürür: (ayıklanmış satırlar, atılan çift kayıt sayısı).
    """
    import json
    from pathlib import Path

    p = Path(path)
    raw = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    best: dict = {}
    order: list = []
    for i, r in enumerate(raw):
        key = (r.get("t") or "", i) if r.get("t") else ("", i)
        if r["id"] not in best:
            best[r["id"]] = (key, r)
            order.append(r["id"])
        elif r.get("t") and best[r["id"]][1].get("t") and r["t"] < best[r["id"]][1]["t"]:
            best[r["id"]] = (key, r)
    rows = [best[i][1] for i in order]
    return rows, len(raw) - len(rows)
