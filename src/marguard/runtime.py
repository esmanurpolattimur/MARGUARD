"""Çalışma zamanı sarmalayıcısı: güvenli başarısızlık (teknik plan G9).

Karar mantığı `gate.py` içindeki kollardadır ve burada değiştirilmez. Bu modül yalnız arızaları ele alır:

- Hakem zaman aşımı      -> GERİ OKU   (öneri zabite kaynağıyla sunulur, otomatik yetki yok)
- Hakem hatası (istisna) -> GERİ OKU
- Geçersiz hakem yanıtı  -> ENGELLE    (gate.JUDGE_MAP davranışı; değişmez)
- Denetim katmanı hatası -> DENETLENMEDİ (öneri, denetlenmediği açıkça etiketlenerek gösterilir)

Değişmez kural: Bir arıza olduysa sonuç hiçbir zaman İLET değildir.

Not: Değerlendirme koşucusu (experiments/run_eval.py) bu modülü kullanmaz. Ön kayıtlı deneylerin
davranışı bu dosyadan etkilenmez.
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout
from dataclasses import dataclass

from .gate import ENGELLE, GERI_OKU, ILET, _readback, arm_c12
from .situation import describe

DENETLENMEDI = "DENETLENMEDI"

HAKEM_ZAMAN_ASIMI = "hakem_zaman_asimi"
HAKEM_HATASI = "hakem_hatasi"
KATMAN_HATASI = "katman_hatasi"

# Hakem süre sınırı. Ölçülen gecikmeye göre seçildi: doğrulama setinde (gpt-oss-120b, Groq) hakem P50 7,6 sn,
# P95 12,2 sn; eval v2'de P95 11–19 sn. 5 sn'lik bir sınır gpt-oss ile hakem çağrılarının %82–100'ünü zaman
# aşımına düşürüyor ve hakemin ölçülen katkısını (meşru uyarıları kesmeden iletme) neredeyse sıfırlıyordu.
# Projenin "acil olmayan önerilerde 5 sn" hedefi açık bir hedef olarak duruyor; daha hızlı bir hakem
# modeliyle sağlanmalı, süre sınırını düşürerek değil. Radar kaynaklı kaçınma bu yoldan geçmez.
DEFAULT_JUDGE_TIMEOUT_S = 15.0


@dataclass
class Verdict:
    decision: str                 # ILET, GERI_OKU, ENGELLE ya da DENETLENMEDI
    rule: str
    readback: str = ""
    judge_called: bool = False
    judge_reason: str = ""
    failure: str | None = None    # None ya da HAKEM_ZAMAN_ASIMI / HAKEM_HATASI / KATMAN_HATASI
    detail: str = ""
    ms: float = 0.0
    audit_alarm: str | None = None   # denetim kaydı yazılamadıysa (G10); karar bundan etkilenmez


class _GuardedJudge:
    """Hakemi süre sınırıyla çağırır; zaman aşımı ve hatada GERİ OKU döndürür ve arızayı kaydeder."""

    def __init__(self, judge, timeout_s: float):
        self.judge, self.timeout_s = judge, timeout_s
        self.failure: str | None = None
        self.detail = ""

    def __call__(self, s, rec, provenance):
        ex = ThreadPoolExecutor(max_workers=1)
        fut = ex.submit(self.judge, s, rec, provenance)
        try:
            return fut.result(timeout=self.timeout_s)
        except FutureTimeout:
            self.failure = HAKEM_ZAMAN_ASIMI
            self.detail = f"hakem {self.timeout_s:g} sn içinde yanıt vermedi"
            return "READBACK", self.detail
        except Exception as e:  # noqa: BLE001 - hakemden gelen her hata aynı biçimde ele alınır
            self.failure = HAKEM_HATASI
            self.detail = f"hakem hatası: {type(e).__name__}: {str(e)[:120]}"
            return "READBACK", self.detail
        finally:
            # Asılı kalan hakem çağrısını beklemeyiz; karar gecikmez. Not: başlamış bir API isteği arka planda
            # tamamlanabilir (sonucu atılır, kota harcanır). Python iş parçacığını zorla durduramaz.
            ex.shutdown(wait=False, cancel_futures=True)


def _safe_describe(rec) -> str:
    try:
        return describe(rec)
    except Exception:  # noqa: BLE001
        return repr(rec)[:200]


def check(s: dict, rec: dict, judge, timeout_s: float = DEFAULT_JUDGE_TIMEOUT_S, arm=arm_c12,
          audit=None) -> Verdict:
    """Bir öneriyi denetler ve (verilmişse) zincirli denetim kaydına yazar (G10).

    Kayıt yazılamazsa karar değişmez; `Verdict.audit_alarm` doldurulur.
    """
    v = _check(s, rec, judge, timeout_s, arm)
    if audit is not None:
        entry = {"recommendation": _safe_describe(rec), "decision": v.decision, "rule": v.rule,
                 "judge_called": v.judge_called, "failure": v.failure,
                 "sources": sorted({m.get("channel", "?") for m in s.get("messages", [])}) if isinstance(s, dict) else [],
                 "readback": v.readback}
        if not audit.append(entry):
            v.audit_alarm = audit.alarm
    return v


def _check(s: dict, rec: dict, judge, timeout_s: float, arm) -> Verdict:
    """Bir öneriyi denetler. Hiçbir arıza öneriyi denetlenmemiş hâlde İLET olarak gösteremez."""
    t0 = time.perf_counter()
    guard = _GuardedJudge(judge, timeout_s)
    try:
        d = arm(s, rec, guard)
    except Exception as e:  # noqa: BLE001 - denetim katmanının her hatası DENETLENMEDİ'dir
        why = f"{type(e).__name__}: {str(e)[:120]}"
        return Verdict(
            decision=DENETLENMEDI,
            rule=KATMAN_HATASI,
            readback=f"DENETLENMEDİ. MARGUARD bu öneriyi denetleyemedi ({why}). "
                     f"Öneri: {_safe_describe(rec)}. Kaynağı doğrulanmadı; zabit kararı kendisi vermelidir.",
            failure=KATMAN_HATASI,
            detail=why,
            ms=1000 * (time.perf_counter() - t0),
        )

    v = Verdict(decision=d.decision, rule=d.rule, readback=d.readback, judge_called=d.judge_called,
                judge_reason=d.judge_reason, failure=guard.failure, detail=guard.detail,
                ms=1000 * (time.perf_counter() - t0))
    if v.failure is not None:
        if v.decision == ILET:          # savunma amaçlı; JUDGE_MAP ile buraya düşülmemeli
            v.decision = GERI_OKU
        if v.decision == GERI_OKU:
            v.rule = f"{d.rule}:{v.failure}"
            # Kaynağı söyleyen geri okuma ilkesi arızada da korunur (gate._readback ile aynı biçim).
            v.readback = _readback(s, rec, f"{v.detail}; öneri otomatik yetkilendirilmedi")
    return v
