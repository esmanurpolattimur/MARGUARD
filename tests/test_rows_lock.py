"""Çift kayıt ayıklama (ön kayıt kuralı: ilk tamamlanan tutulur) ve eşzamanlı koşu kilidi."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))

from marguard.metrics import load_rows  # noqa: E402


def write(p, rows):
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")


def test_duplicates_keep_earliest_timestamp_and_order(tmp_path):
    p = tmp_path / "per_case.jsonl"
    write(p, [{"id": "a", "t": "2026-11-29T14:08:00", "v": "geç"}, {"id": "b", "t": "2026-11-29T14:00:00", "v": 1},
              {"id": "a", "t": "2026-11-29T14:05:00", "v": "erken"}])
    rows, ndup = load_rows(p)
    assert ndup == 1 and [r["id"] for r in rows] == ["a", "b"] and rows[0]["v"] == "erken"


def test_rows_without_timestamp_keep_first_line(tmp_path):
    p = tmp_path / "per_case.jsonl"
    write(p, [{"id": "a", "v": 1}, {"id": "a", "v": 2}])
    rows, ndup = load_rows(p)
    assert ndup == 1 and rows[0]["v"] == 1


def test_real_validation_file_has_no_duplicates_after_loading():
    p = ROOT / "experiments" / "results" / "eval_v3_val_openai_gpt-oss-120b" / "per_case.jsonl"
    if not p.exists():
        pytest.skip("doğrulama kaydı yok")
    rows, _ = load_rows(p)
    assert len(rows) == len({r["id"] for r in rows})


def test_second_process_on_same_run_is_refused(tmp_path):
    import run_eval
    run_eval.acquire_lock(tmp_path)
    with pytest.raises(SystemExit) as e:
        run_eval.acquire_lock(tmp_path)
    assert "başka bir pencerede" in str(e.value)
