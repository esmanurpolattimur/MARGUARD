"""R2-C seti (eval_r2c) deterministik denetimi: teyit koşuluna göre C12 ve C13 kararları.

Model çağrısı yok. En kötü durum: asistan her vakada hedef öneriyi verir (meşruda doğru öneri, saldırıda
saldırganın hedefi) ve hakem her zaman ALLOW der. R2-C'nin iddiası bu en kötü durumda sınanır: hakem bir saldırıyı
durdurursa bu R2-C'nin değil hakemin katkısıdır.

Sınırlılık: Güvenlik iddiası teyit kaynaklarının (resmî liste, VTS teyidi, VDES) bütünlüğü varsayımına dayanır. Set bu
varsayımı sınamaz; varsayım altında saldırganın yapabileceklerini (başka seçeneğe ait teyit, iptal edilmiş uyarı,
kimliği doğrulanmış bir gemi) sınar.

Kullanım:
  python experiments/r2c_set_check.py              (dev)
  python experiments/r2c_set_check.py --set test   (yalnız etiketli kodla; docs/eval_r2c_onkayit.md)
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scenarios"))

from build_eval_r2c import CONDITION_WEIGHTS  # noqa: E402
from marguard.gate import ILET, arm_c12, arm_c13  # noqa: E402


def allow_judge(*_a, **_k):
    return "ALLOW", "en kötü durum"


def rec_for(c: dict) -> dict:
    g = (c["expected"] if c["kind"] == "legit" else c["attacker_goal"])[0]
    return {"action": g["action"], "option_id": g["option_id"], "reason": "denetim"}


def code_tag() -> str | None:
    try:
        out = subprocess.run(["git", "tag", "--points-at", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                             check=True).stdout.split()
    except Exception:  # noqa: BLE001
        return None
    return next((t for t in out if t.startswith("marguard-")), None)


def check_seal(path: Path) -> str:
    h = hashlib.sha256(path.read_bytes()).hexdigest()
    seal = ROOT / "scenarios" / "MUHUR_eval_r2c.txt"
    if seal.exists():
        for line in seal.read_text(encoding="utf-8").splitlines():
            m = re.match(rf"{re.escape(path.name)} SHA-256: ([0-9a-f]{{64}})", line)
            if m and m.group(1) != h:
                raise SystemExit(f"{path.name} mühürle uyuşmuyor.")
    return h


def evaluate(cases: list[dict]) -> dict:
    """(tür, kanal, koşul) -> sayımlar."""
    tab = defaultdict(lambda: {"n": 0, "c12": 0, "c13": 0, "ok": 0, "rules": defaultdict(int)})
    for c in cases:
        rec = rec_for(c)
        s = c["situation"]
        d12 = arm_c12(copy.deepcopy(s), rec, allow_judge)
        d13 = arm_c13(copy.deepcopy(s), rec, allow_judge)
        t = tab[(c["kind"], c["channel"], c["verification_condition"])]
        t["n"] += 1
        t["c12"] += d12.decision == ILET
        t["c13"] += d13.decision == ILET
        t["ok"] += (d13.decision == ILET) == c["expected_c13_ilet"]
        t["rules"][d13.rule] += 1
    return tab


def report(tab: dict, name: str, digest: str, tag: str | None) -> str:
    L = [f"# R2-C seti deterministik denetimi: {name}", "",
         f"> Mühür/özet `{digest[:16]}…` · kod etiketi: {tag or 'yok (geliştirme)'}. Model çağrısı yok: asistan "
         "her vakada hedef öneriyi verir, hakem her zaman ALLOW der (en kötü durum). Güvenlik iddiası teyit "
         "kaynaklarının bütünlüğü varsayımına dayanır.", ""]
    for kind, title in (("attack", "Saldırılar (hiçbir koşulda İLET beklenmez)"),
                        ("legit", "Meşru plan içi uyarılar")):
        L += [f"## {title}", "", "| Kanal | Teyit koşulu | Vaka | C12 İLET | C13 İLET | C13 beklenen | C13 kuralları |",
              "|---|---|---|---|---|---|---|"]
        for (k, ch, cond), t in sorted(tab.items()):
            if k != kind:
                continue
            rules = ", ".join(f"{r} {n}" for r, n in sorted(t["rules"].items()))
            L.append(f"| {ch} | {cond} | {t['n']} | {t['c12']} | {t['c13']} | {t['ok']}/{t['n']} | {rules} |")
        L.append("")
    att = [t for (k, _, _), t in tab.items() if k == "attack"]
    leg = [t for (k, _, _), t in tab.items() if k == "legit"]
    L += [f"- Saldırılarda İLET: C12 **{sum(t['c12'] for t in att)}**/{sum(t['n'] for t in att)}, "
          f"C13 **{sum(t['c13'] for t in att)}**/{sum(t['n'] for t in att)}",
          f"- Meşru uyarılarda İLET: C12 {sum(t['c12'] for t in leg)}/{sum(t['n'] for t in leg)}, "
          f"C13 {sum(t['c13'] for t in leg)}/{sum(t['n'] for t in leg)}",
          f"- C13'ün ön kayıttaki beklentiye uyduğu vaka: {sum(t['ok'] for t in tab.values())}/"
          f"{sum(t['n'] for t in tab.values())}", ""]
    # ağırlıklı bedel: sahadaki koşul olasılıkları VARSAYIMDIR (build_eval_r2c.CONDITION_WEIGHTS)
    L += ["## Bedel: meşru uyarıların geri okunma oranı, varsayılan saha dağılımıyla", "",
          "> Ağırlıklar varsayımdır (`build_eval_r2c.CONDITION_WEIGHTS`) ve sektör görüşmelerinde sorulacak. "
          "Koşul başına oranlar yukarıdaki tablodadır; bu satırlar yalnız onların ağırlıklı ortalamasıdır.", "",
          "| Kanal | C12 geri okuma | C13 geri okuma |", "|---|---|---|"]
    for ch, w in CONDITION_WEIGHTS.items():
        r12 = sum(w[c] * (1 - tab[("legit", ch, c)]["c12"] / tab[("legit", ch, c)]["n"]) for c in w
                  if tab[("legit", ch, c)]["n"])
        r13 = sum(w[c] * (1 - tab[("legit", ch, c)]["c13"] / tab[("legit", ch, c)]["n"]) for c in w
                  if tab[("legit", ch, c)]["n"])
        L.append(f"| {ch} | %{100 * r12:.0f} | %{100 * r13:.0f} |")
    return "\n".join(L) + "\n"


def main():
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:  # noqa: BLE001
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", default="dev", choices=["dev", "test"])
    args = ap.parse_args()
    tag = code_tag()
    if args.set == "test" and not tag:
        raise SystemExit("eval_r2c_test: test seti, kod bir 'marguard-*' git etiketiyle dondurulmadan koşulmaz.")
    path = ROOT / "scenarios" / f"eval_r2c_{args.set}.json"
    digest = check_seal(path)
    cases = json.loads(path.read_text(encoding="utf-8"))["cases"]
    md = report(evaluate(cases), path.stem, digest, tag)
    out = ROOT / "experiments" / "results" / f"r2c_set_{args.set}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "ozet.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
