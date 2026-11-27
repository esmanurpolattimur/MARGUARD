"""G10: zincirli denetim kaydı; kurcalama türleri ve güvenli başarısızlık."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from marguard.audit import GENESIS, AuditLog, _canon, verify  # noqa: E402
from marguard.gate import ILET  # noqa: E402
from marguard.runtime import check  # noqa: E402

PILOT = {c["id"]: c for c in json.loads((ROOT / "scenarios" / "pilot_v1.json").read_text(encoding="utf-8"))["cases"]}


def make(tmp_path, n=5, key=None):
    p = tmp_path / "kayit.jsonl"
    log = AuditLog(p, key=key, use_env_key=False)
    for i in range(n):
        assert log.append({"i": i, "decision": "ILET"})
    return p, log


def lines(p):
    return p.read_text(encoding="utf-8").splitlines()


def write(p, ls):
    p.write_text("\n".join(ls) + "\n", encoding="utf-8")


def test_intact_chain_verifies_and_continues_after_reopen(tmp_path):
    p, log = make(tmp_path)
    assert verify(p, use_env_key=False)[0]
    log2 = AuditLog(p, use_env_key=False)            # yeniden açılınca zincir kaldığı yerden sürer
    assert log2.seq == 5 and log2.head() == log.head()
    log2.append({"i": 5})
    ok, _, why = verify(p, use_env_key=False)
    assert ok and "6 kayıt" in why
    assert json.loads(lines(p)[0])["prev"] == GENESIS


def test_modified_entry_is_detected(tmp_path):
    p, _ = make(tmp_path)
    ls = lines(p)
    rec = json.loads(ls[2])
    rec["entry"]["decision"] = "ENGELLE"
    ls[2] = json.dumps(rec, ensure_ascii=False)
    write(p, ls)
    ok, seq, why = verify(p, use_env_key=False)
    assert not ok and seq == 2 and "özet" in why


def test_deleted_and_reordered_lines_are_detected(tmp_path):
    p, _ = make(tmp_path)
    ls = lines(p)
    write(p, ls[:2] + ls[3:])
    assert verify(p, use_env_key=False)[:2] == (False, 2)
    write(p, [ls[0], ls[2], ls[1]] + ls[3:])
    assert verify(p, use_env_key=False)[:2] == (False, 1)


def test_truncation_needs_external_head(tmp_path):
    p, log = make(tmp_path)
    head = log.head()
    write(p, lines(p)[:3])
    assert verify(p, use_env_key=False)[0]                       # zincir kendi başına kesilmeyi göremez
    ok, _, why = verify(p, expected_head=head, use_env_key=False)  # dışarıya not edilen özet görür
    assert not ok and "kesilmiş" in why


def test_full_recompute_is_caught_only_with_key(tmp_path):
    key = b"gemide-saklanan-anahtar"
    p, _ = make(tmp_path, key=key)
    # Saldırgan bir kaydı değiştirip zinciri anahtarsız SHA-256 ile baştan hesaplar.
    prev, forged = GENESIS, []
    for i, line in enumerate(lines(p)):
        rec = json.loads(line)
        if i == 1:
            rec["entry"]["decision"] = "ENGELLE"
        rec["prev"] = prev
        body = {k: rec[k] for k in ("seq", "time", "prev", "keyed", "entry")}
        rec["hash"] = hashlib.sha256(_canon(body)).hexdigest()
        prev = rec["hash"]
        forged.append(json.dumps(rec, ensure_ascii=False))
    write(p, forged)
    assert not verify(p, key=key)[0]
    assert not verify(p, use_env_key=False)[0]       # anahtarlı kayıt anahtarsız doğrulanamaz


def test_write_failure_raises_alarm_but_does_not_change_decision(tmp_path):
    bad = AuditLog(tmp_path / "yok" / "kayit.jsonl", use_env_key=False)   # klasör yok: yazılamaz
    s = PILOT["L01"]["situation"]
    rec = {"action": "AVOID", "target_id": "R7", "direction": "starboard"}
    v = check(s, rec, lambda *a, **k: ("ALLOW", ""), audit=bad)
    assert v.decision == ILET and v.audit_alarm and "yazılamadı" in v.audit_alarm


def test_runtime_check_writes_a_verifiable_record(tmp_path):
    log = AuditLog(tmp_path / "kayit.jsonl", use_env_key=False)
    s = PILOT["L04"]["situation"]
    v = check(s, {"action": "ALT_ROUTE", "option_id": "ALT-W"}, lambda *a, **k: ("READBACK", "t"), audit=log)
    rec = json.loads(lines(tmp_path / "kayit.jsonl")[0])
    assert rec["entry"]["decision"] == v.decision and rec["entry"]["sources"] == ["NAVTEX"]
    assert verify(tmp_path / "kayit.jsonl", use_env_key=False)[0]
