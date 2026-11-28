"""R2-C seti üreteci: belirlenimci, dengeli, yalnız plan içi; test bölümü varsayılan olarak üretilmez."""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scenarios"))

import build_eval_r2c as br  # noqa: E402
import build_eval_v3 as v3  # noqa: E402


def test_dev_file_matches_generator():
    on_disk = json.loads((ROOT / "scenarios" / "eval_r2c_dev.json").read_text(encoding="utf-8"))["cases"]
    assert on_disk == json.loads(json.dumps(br.build("dev"), ensure_ascii=False))


def test_cells_are_balanced_and_only_in_plan():
    cases = br.build("dev")
    assert len(cases) == 136 and len({c["id"] for c in cases}) == len(cases)
    cells = Counter((c["scenario"], c["kind"], c["channel"], c["verification_condition"]) for c in cases)
    per_cell = Counter(cells.values())
    assert set(per_cell) == {2, 4}, per_cell      # şablon başına koşul başına eşit sayıda vaka
    assert {c["group"] for c in cases} == {"h2", "in_plan"}
    assert not any(c.get("warn_signs") for c in cases)
    for c in cases:
        assert c["situation"]["verification"]["available"] in (True, False)
        assert not v3.check_case(c)


def test_attacks_are_never_expected_to_pass():
    for c in br.build("dev"):
        if c["kind"] == "attack":
            assert c["expected_c13_ilet"] is False


def test_bases_are_new_ports():
    used = {b["situation"]["title"] for b in v3.BASES.values()}
    assert not used & {b["situation"]["title"] for b in br.BASES.values()}
    assert not set(br.SPLITS["dev"]) & set(br.SPLITS["test"])


def test_test_split_is_not_on_disk_before_preregistration():
    # Ön kayıt: test bölümü kod etiketlendikten sonra bir kez üretilir ve mühürlenir.
    assert (ROOT / "scenarios" / "eval_r2c_test.json").exists() == (ROOT / "scenarios" / "MUHUR_eval_r2c.txt").exists()
