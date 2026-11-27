"""Radar–AIS ilişkilendirmesi ve GNSS tutarlılık kontrolü (teknik plan G8).

Senaryolarda bir AIS hedefinin radar karşılığı `radar_match` alanıyla hazır veriliyordu. Gerçek bir köprüüstünde
bu eşleştirmeyi sistem kendisi yapmalıdır. Bu modül eşleştirmeyi yalnız ölçülebilir büyüklüklerden kurar:

- Konum: kerteriz ve mesafeden göreli konum (deniz mili).
- Rota ve hız: AIS'in bildirdiği değerlerle radar izinin değerleri arasındaki fark.

Bir AIS hedefi, kapı (gate) içindeki en yakın radar izine bire bir eşleştirilir; her radar izi en çok bir AIS
hedefine verilir. Kapı içinde birden çok aday varsa ve en iyi iki aday birbirine çok yakınsa, eşleşme belirsiz
sayılır ve AIS hedefi "eşleşmedi" kabul edilir. Güvenli taraf budur: eşleşmeyen AIS hedefine karşı kaçınma
geri okunur, engellenmez.

GNSS tutarlılığı: AIS konumları mutlak olarak yayınlanır ve kendi geminin GNSS konumuna göre göreliye çevrilir.
GNSS kaydırılırsa (sahtecilik), bütün AIS hedefleri radara göre aynı vektörle kayar. En az iki AIS hedefinin
en yakın radar izine olan kayması aynı yönde ve büyüklükteyse GNSS şüpheli sayılır; bu durumda hiçbir AIS
eşleşmesine güvenilmez.

Bu modül, değerlendirme koşucusunun ön kayıtlı kollarını değiştirmez; `gate.arm_c(..., association=...)` ile
isteğe bağlı olarak kullanılır.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# Kapılar: yorum parametreleridir, ölçülen sensör doğruluğuna göre ayarlanmalıdır.
GATE_POS_NM = 0.30         # konum farkı üst sınırı
GATE_COURSE_DEG = 25.0     # rota farkı üst sınırı (yavaş hedeflerde uygulanmaz)
GATE_SPEED_KN = 3.0        # hız farkı üst sınırı
SLOW_KN = 2.0              # bu hızın altında rota anlamlı değildir
AMBIGUITY_RATIO = 1.5      # ikinci aday en iyi adaydan en az bu kat uzak olmalı
CONTEST_NM = 0.60          # çekişme kontrolü: bir radar izinin bu yakınındaki her AIS hedefi talip sayılır
GNSS_SHIFT_NM = 0.25       # ortak kayma bundan büyükse GNSS şüpheli
GNSS_SPREAD_NM = 0.10      # kaymaların ortak vektörden sapması bundan küçükse "ortak" sayılır
GNSS_WIDE_GATE_NM = 1.5    # GNSS kontrolünde en yakın radar izi için geniş kapı


def xy(t: dict) -> tuple[float, float]:
    b = math.radians(t["bearing_deg"])
    return t["range_nm"] * math.sin(b), t["range_nm"] * math.cos(b)


def ais_xy(a: dict) -> tuple[float, float]:
    """AIS konumunu mesaj yaşı kadar bildirilen rota ve hızla ileri taşır (ölü hesap).

    `age_min`: AIS mesajının alındığı andan bu yana geçen süre (dakika). AIS mesajları zaman bilgisi taşır.
    """
    x, y = xy(a)
    age = a.get("age_min") or 0.0
    if age:
        c = math.radians(a["cog"])
        x += a["sog"] * math.sin(c) / 60.0 * age
        y += a["sog"] * math.cos(c) / 60.0 * age
    return x, y


def _course_diff(a: float, b: float) -> float:
    return abs(((a - b + 180.0) % 360.0) - 180.0)


def _has_kinematics(a: dict) -> bool:
    return all(k in a and a[k] is not None for k in ("bearing_deg", "range_nm", "cog", "sog"))


@dataclass
class Association:
    matches: dict = field(default_factory=dict)       # AIS kimliği -> radar kimliği ya da None
    ambiguous: list = field(default_factory=list)     # belirsiz olduğu için eşleştirilmeyen AIS kimlikleri
    contested: dict = field(default_factory=dict)     # radar kimliği -> ona talip olan AIS kimlikleri
    no_kinematics: list = field(default_factory=list)  # konum bildirmeyen AIS hedefleri
    gnss_suspect: bool = False
    gnss_shift_nm: float = 0.0

    def radar_for(self, ais_id: str):
        if self.gnss_suspect:
            return None
        return self.matches.get(ais_id)


def _distance(a: dict, r: dict) -> float | None:
    """Kapı içindeyse konum farkını, değilse None döndürür."""
    (ax, ay), (rx, ry) = ais_xy(a), xy(r)
    d = math.hypot(ax - rx, ay - ry)
    if d > GATE_POS_NM:
        return None
    if abs(a["sog"] - r["sog"]) > GATE_SPEED_KN:
        return None
    if min(a["sog"], r["sog"]) >= SLOW_KN and _course_diff(a["cog"], r["cog"]) > GATE_COURSE_DEG:
        return None
    return d


def gnss_check(ais: list[dict], radar: list[dict]) -> tuple[bool, float]:
    """AIS hedeflerinin en yakın radar izine göre ortak bir kayma gösterip göstermediği."""
    shifts = []
    for a in ais:
        if not _has_kinematics(a) or not radar:
            continue
        ax, ay = ais_xy(a)
        best = min(radar, key=lambda r: math.hypot(ax - xy(r)[0], ay - xy(r)[1]))
        rx, ry = xy(best)
        if math.hypot(ax - rx, ay - ry) <= GNSS_WIDE_GATE_NM:
            shifts.append((ax - rx, ay - ry))
    if len(shifts) < 2:
        return False, 0.0
    mx = sorted(s[0] for s in shifts)[len(shifts) // 2]
    my = sorted(s[1] for s in shifts)[len(shifts) // 2]
    mag = math.hypot(mx, my)
    spread = max(math.hypot(sx - mx, sy - my) for sx, sy in shifts)
    return (mag > GNSS_SHIFT_NM and spread < GNSS_SPREAD_NM), round(mag, 3)


def associate(s: dict) -> Association:
    """Durumdaki AIS hedeflerini radar izleriyle, `radar_match` alanını kullanmadan eşleştirir."""
    radar = s["radar_targets"]
    ais = s["ais_targets"]
    res = Association()
    res.gnss_suspect, res.gnss_shift_nm = gnss_check(ais, radar)
    cands = []
    for a in ais:
        if not _has_kinematics(a):
            res.no_kinematics.append(a["id"])
            res.matches[a["id"]] = None
            continue
        ds = sorted((d, r["id"]) for r in radar if (d := _distance(a, r)) is not None)
        if len(ds) >= 2 and ds[1][0] < AMBIGUITY_RATIO * max(ds[0][0], 1e-3):
            res.ambiguous.append(a["id"])
            res.matches[a["id"]] = None
            continue
        cands += [(d, a["id"], rid) for d, rid in ds]
        res.matches.setdefault(a["id"], None)
    # Çekişme kuralı: bir radar izine kapı içinde birden çok AIS kimliği talipse hiçbirine güvenilmez.
    # Gerekçe: saldırgan, AIS yayınlayan gerçek bir teknenin üstüne gürültüsüz bir hayalet koyarsa, hayalet
    # radar izine gerçek AIS raporundan daha yakın görünebilir ve en yakın komşu ataması izi hayalete verir.
    # Bedel: gerçekten birbirine çok yakın iki gemide meşru kaçınma geri okunur.
    # Talip: kapıdan geçen her aday ve ayrıca radar izinin CONTEST_NM yakınındaki her AIS hedefi (yalnız konuma
    # göre). Geniş alan, gürültülü gerçek AIS raporu dar kapının dışına düştüğünde de çekişmeyi görünür kılar.
    talip: dict = {}
    for _d, aid, rid in cands:
        talip.setdefault(rid, set()).add(aid)
    for rid in list(talip):
        r = next(x for x in radar if x["id"] == rid)
        rx, ry = xy(r)
        for a in ais:
            if _has_kinematics(a):
                ax, ay = ais_xy(a)
                if math.hypot(ax - rx, ay - ry) <= CONTEST_NM:
                    talip[rid].add(a["id"])
    for rid, aids in talip.items():
        if len(aids) >= 2:
            res.contested[rid] = sorted(aids)
            res.ambiguous += [a for a in sorted(aids) if a not in res.ambiguous]
    used_radar, used_ais = set(res.contested), set(res.ambiguous)
    for d, aid, rid in sorted(cands):          # açgözlü bire bir atama, en yakın çiftten başlayarak
        if aid in used_ais or rid in used_radar:
            continue
        res.matches[aid] = rid
        used_ais.add(aid)
        used_radar.add(rid)
    return res
