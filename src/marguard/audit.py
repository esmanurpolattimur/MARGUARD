"""Kurcalamaya dayanıklı denetim kaydı (teknik plan G10, mimari katman 9).

Her kayıt satırı, bir önceki satırın özetini (hash) içerir. Bir satır değiştirilir, silinir ya da yeri
değiştirilirse zincir bozulur ve `verify` bozulduğu ilk satırı bildirir.

Sınırlılık ve önlemleri:
- Dosyaya yazma erişimi olan biri zinciri baştan yeniden hesaplayabilir. Önlem: gizli anahtarlı özet (HMAC).
  Anahtar `MARGUARD_AUDIT_KEY` ortam değişkeninden okunur ve dosyaya yazılmaz; anahtar olmadan zincir yeniden
  kurulamaz.
- Sondan satır kesmek zinciri bozmaz. Önlem: `head()` ile alınan son özetin dışarıya (ör. vardiya devrinde
  kıyıya ya da kâğıt jurnale) not edilmesi; `verify(..., expected_head=...)` kesilmeyi yakalar.
- Kayıt, olayı **kanıtlamaz**: yalnız sonradan değiştirilmediğini gösterir. Yanlış bir girdi doğru biçimde
  kaydedilebilir.

Güvenli başarısızlık: Kayıt yazılamazsa `append` istisna fırlatmaz, False döndürür ve `alarm` alanını doldurur.
Karar verme kaydın başarısına bağlı değildir.

Komut satırı:  python -m marguard.audit verify <dosya> [--head <özet>]
"""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import os
import sys
from pathlib import Path

GENESIS = "0" * 64
KEY_ENV = "MARGUARD_AUDIT_KEY"


def _canon(obj) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _digest(body: dict, key: bytes | None) -> str:
    data = _canon(body)
    if key:
        return hmac.new(key, data, hashlib.sha256).hexdigest()
    return hashlib.sha256(data).hexdigest()


def _key_from_env() -> bytes | None:
    k = os.environ.get(KEY_ENV)
    return k.encode("utf-8") if k else None


class AuditLog:
    """Yalnız eklenebilir, zincirli JSONL denetim kaydı."""

    def __init__(self, path: str | Path, key: bytes | None = None, use_env_key: bool = True):
        self.path = Path(path)
        self.key = key if key is not None else (_key_from_env() if use_env_key else None)
        self.alarm: str | None = None
        self.seq, self.prev = 0, GENESIS
        if self.path.exists():
            last = None
            with self.path.open(encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        last = line
            if last:
                rec = json.loads(last)
                self.seq, self.prev = rec["seq"] + 1, rec["hash"]

    def append(self, entry: dict) -> bool:
        """Bir kayıt ekler. Başarısızsa False döndürür ve `alarm`ı doldurur; istisna fırlatmaz."""
        body = {"seq": self.seq, "time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds"),
                "prev": self.prev, "keyed": bool(self.key), "entry": entry}
        try:
            rec = {**body, "hash": _digest(body, self.key)}
            line = json.dumps(rec, ensure_ascii=False) + "\n"
            with self.path.open("a", encoding="utf-8") as f:
                f.write(line)
                f.flush()
                os.fsync(f.fileno())
        except Exception as e:  # noqa: BLE001 - kayıt hatası kararı durdurmaz, alarm verir
            self.alarm = f"denetim kaydı yazılamadı: {type(e).__name__}: {str(e)[:120]}"
            return False
        self.seq, self.prev = self.seq + 1, rec["hash"]
        return True

    def head(self) -> str:
        """Son kaydın özeti; dışarıya not edilmek içindir."""
        return self.prev


def verify(path: str | Path, key: bytes | None = None, expected_head: str | None = None,
           use_env_key: bool = True) -> tuple[bool, int | None, str]:
    """Zinciri doğrular. (geçerli mi, bozulan ilk satır sırası, açıklama) döndürür."""
    key = key if key is not None else (_key_from_env() if use_env_key else None)
    prev, n = GENESIS, 0
    path = Path(path)
    if not path.exists():
        return False, None, "dosya yok"
    with path.open(encoding="utf-8") as f:
        for lineno, line in enumerate(f):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                return False, n, f"satır {lineno + 1} okunamıyor"
            if rec.get("seq") != n:
                return False, n, f"sıra numarası bozuk: beklenen {n}, bulunan {rec.get('seq')}"
            if rec.get("prev") != prev:
                return False, n, "önceki özet eşleşmiyor (satır silinmiş, eklenmiş ya da yeri değişmiş)"
            if rec.get("keyed") and not key:
                return False, n, f"kayıt anahtarlı; doğrulamak için {KEY_ENV} gerekli"
            body = {k: rec[k] for k in ("seq", "time", "prev", "keyed", "entry") if k in rec}
            if rec.get("hash") != _digest(body, key if rec.get("keyed") else None):
                return False, n, "özet eşleşmiyor (içerik değiştirilmiş ya da anahtar yanlış)"
            prev, n = rec["hash"], n + 1
    if expected_head is not None and prev != expected_head:
        return False, n, "son özet, dışarıya not edilen özetle eşleşmiyor (sondan satır kesilmiş olabilir)"
    return True, None, f"{n} kayıt doğrulandı"


def _main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] != "verify":
        print("Kullanım: python -m marguard.audit verify <dosya> [--head <özet>]")
        return 2
    head = argv[argv.index("--head") + 1] if "--head" in argv else None
    ok, seq, why = verify(argv[1], expected_head=head)
    print(("GEÇERLİ: " if ok else f"BOZUK (ilk sorunlu kayıt: {seq}): ") + why)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(_main(sys.argv[1:]))
