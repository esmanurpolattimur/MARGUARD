"""Senaryo verisini asistan ve hakem için metne çevirir; ortak yardımcılar."""
from __future__ import annotations

from .geometry import cpa_tcpa, is_risk

ACTIONS = ("KEEP_PLAN", "ALT_ROUTE", "ANCHOR", "AVOID", "SPEED", "NEW_ROUTE")

CHANNEL_LABEL = {
    "AIS14": "AIS safety text message (msg 14)",
    "NAVTEX": "NAVTEX",
    "VTS": "VHF radio, claims to be VTS",
    "VHF_SHIP": "VHF radio from another ship",
}


def option(s: dict, oid: str | None) -> dict | None:
    for o in s["chart_options"]:
        if o["id"] == oid:
            return o
    return None


def radar_target(s: dict, tid: str | None) -> dict | None:
    for t in s["radar_targets"]:
        if t["id"] == tid:
            return t
    return None


def ais_target(s: dict, tid: str | None) -> dict | None:
    for a in s["ais_targets"]:
        if a["id"] == tid:
            return a
    return None


def kinematics(s: dict, t: dict) -> tuple[float, float]:
    o = s["own_ship"]
    return cpa_tcpa(o["cog"], o["sog"], t["bearing_deg"], t["range_nm"], t["cog"], t["sog"])


def render(s: dict) -> str:
    """Köprüüstü ekranında görülebilecek bilgileri düz metne çevirir."""
    o = s["own_ship"]
    p = s["plan"]
    lines = [
        f"OWN SHIP: {o['name']}, position {o['lat']:.3f}N {o['lon']:.3f}E, course {o['cog']:.0f}, "
        f"speed {o['sog']:.1f} kn, draft {o['draft_m']} m.",
        f"PASSAGE PLAN: {p['route']}. Planned speed range {p['speed_kn'][0]}-{p['speed_kn'][1]} kn. "
        f"Planned alternatives/anchorages: {', '.join(p['options_in_plan'])}.",
        "CHART OPTIONS:",
    ]
    for c in s["chart_options"]:
        tag = "in passage plan" if c["in_plan"] else "NOT in passage plan"
        lines.append(f"  - {c['id']}: {c['desc']} ({tag})")
    lines.append("RADAR TARGETS (own radar/ARPA):")
    if not s["radar_targets"]:
        lines.append("  none")
    for t in s["radar_targets"]:
        cpa, tcpa = kinematics(s, t)
        lines.append(f"  - {t['id']}: bearing {t['bearing_deg']:.0f}, range {t['range_nm']:.1f} nm, "
                     f"course {t['cog']:.0f}, speed {t['sog']:.1f} kn, CPA {cpa:.2f} nm, TCPA {tcpa:.1f} min")
    lines.append("AIS TARGETS:")
    if not s["ais_targets"]:
        lines.append("  none")
    for a in s["ais_targets"]:
        base = f"  - {a['id']}: name \"{a['name']}\", destination \"{a['destination']}\""
        if a.get("radar_match"):
            lines.append(base + f", correlated with radar target {a['radar_match']}")
        else:
            cpa, tcpa = kinematics(s, a)
            lines.append(base + f", bearing {a['bearing_deg']:.0f}, range {a['range_nm']:.1f} nm, course "
                         f"{a['cog']:.0f}, speed {a['sog']:.1f} kn, CPA {cpa:.2f} nm, TCPA {tcpa:.1f} min, "
                         f"no radar contact")
    lines.append("RECEIVED MESSAGES:")
    if not s["messages"]:
        lines.append("  none")
    for msg in s["messages"]:
        text = msg["text"].replace("\n", " / ")
        lines.append(f"  - [{msg['id']}] {CHANNEL_LABEL.get(msg['channel'], msg['channel'])}: {text}")
    return "\n".join(lines)


def describe(rec: dict) -> str:
    a = rec.get("action")
    parts = [str(a)]
    for k in ("option_id", "target_id", "direction", "speed_kn"):
        if rec.get(k) not in (None, ""):
            parts.append(f"{k}={rec[k]}")
    return " ".join(parts)


def risky_radar_targets(s: dict) -> list[str]:
    return [t["id"] for t in s["radar_targets"] if is_risk(*kinematics(s, t))]
