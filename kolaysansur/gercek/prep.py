"""Gerçek mod karar öncesi etiket düzeltmesi (video.decide çağırır, yalnız 'tüm kadınlar' seviyesinde).

Anime kuralları kişiyi ve cinsiyeti etiketleyiciden okuyor; canlı çekimde arkadan görünen kişide bu tutmuyor
(Mentalist klibi, kullanıcı 2026-11-26: 0:18 Lisbon arkadan, 0:49 kalabalıkta sırtı dönük kadınlar, 2:43
kısmi sırt, 3:11):
- JoyTag sırttan kırpıma no_humans 0.3-0.44 diyor → kişi elendi. Kişiyi RTMDet zaten buldu: no_humans atılır.
- Yüzsüz örnekte JoyTag kadına sık 1boy diyor (yüzü görülen izlerde ölçüm: kadınların yüzsüz örneklerinin
  %18'i erkek sayılıyordu). Tesettürde belirsiz kişi kadın sayılır; erkek için ya izde yüzden kesin erkek
  (genderage ≥ 0.85) ya da yüzsüzde belirgin JoyTag erkek sinyali (1boy ≥ MALE_TAG ve 1girl'den MALE_GAP fazla:
  kadın örneklerinin %3'ü, erkeklerin %43'ü bunu geçiyor) gerekir. Analizde bedenden kadın skoru varsa
  (gender.py, SigLIP2; eski analize tools/gercek_cinsiyet.py ekler) JoyTag yerine o kullanılır.
- İzde yüz kesin bir cinsiyet gösterdiyse izin yüzsüz örnekleri de o cinsiyettir.
"""
from __future__ import annotations

import numpy as np

from ..rules import WOMAN_MIN
from .gender import KADIN_ESIK

FACE_SURE = 0.85
MALE_TAG, MALE_GAP = 0.6, 0.2
# Kafası hiç görülmeyen iz (gender.py kisi_skor / sirt_skor; Mentalist 422 kafasız iz, 2026-11-26). Kullanıcı:
# "kişi olmayan parçalar != kafası olmayan parçalar. arkası dönük kadın da sansürlenmeli".
# - kisi < KISI_ESIK: el, kamera, çiçek, ağaç, nesne → kadın sayılmaz.
# - kişiyse: sırttan kadın skoru ≥ SIRT_ESIK ya da genel kadın skoru belirgin (≥ HEADLESS_WOMAN) → kadın.
#   Genel kadın skoru yalnız saç görünen kırpımda yanılıyor (arkadan uzun sarı saç −0.016); sırt cümleleri
#   uçlarda net, ortada (−0.005..+0.006) karışık: tesettürde kaçırmamak için alt uç.
KISI_ESIK = 0.0
SIRT_ESIK = -0.005
HEADLESS_WOMAN = 0.02
# Skorlar kafasız izde iyi/kötüyü tek başına ayırmıyor (Mentalist'te elle bakılan 48 iz: kişi/sırt skorları
# örtüşüyor). Ayıran iz uzunluğu: yanlışların çoğu 1-3 örneklik (<1 sn) bulanık bacak/yürüyüş/kâğıt parçası,
# sırtı dönük gerçek kadınlar ≥ 5 örnek. Kısa yanlış kararma ekranda çakan siyah leke olarak görünüyordu.
HEADLESS_MIN_SAMPLES = 5


def _face_gender(samples) -> str | None:
    m = f = 0
    for s in samples:
        t = s["tags"]
        if "yas" not in t:
            continue
        m += t.get("1boy", 0) >= FACE_SURE
        f += t.get("1girl", 0) >= FACE_SURE
    if m == f:
        return None
    return "male" if m > f else "female"


def _set(t: dict, g: str) -> None:
    girl, boy = t.get("1girl", 0), t.get("1boy", 0)
    if g == "male":
        t["1boy"] = max(boy, 0.8)
        t["1girl"] = min(girl, 0.2)
    else:
        t["1girl"] = max(girl, WOMAN_MIN + 0.05)
        t["1boy"] = min(boy, 0.3)
        t.pop("multiple_boys", None)


def prep_tesettur(analysis: dict) -> None:
    """analysis içinde (yerinde, bir kez) örnek etiketlerini düzeltir."""
    if analysis.get("_prep_tesettur"):
        return
    analysis["_prep_tesettur"] = True
    headed = {str(c["track"]) for f in analysis["frames"] for c in f.get("chars", []) if c["heads"]}
    for tid, tr in analysis["tracks"].items():
        fg = _face_gender(tr["samples"])
        # Bedenden cinsiyet (gender.py, SigLIP2): izin yüzsüz örneklerinin ortancası; örnek tek tek gürültülü
        bs = [x["tags"]["kadin_skor"] for x in tr["samples"] if "kadin_skor" in x["tags"] and "yas" not in x["tags"]]
        bs = bs or [x["tags"]["kadin_skor"] for x in tr["samples"] if "kadin_skor" in x["tags"]]
        bodyg = None if not bs else ("female" if float(np.median(bs)) >= KADIN_ESIK else "male")
        if fg is None and tid not in headed:
            med = lambda k: float(np.median([x["tags"][k] for x in tr["samples"] if k in x["tags"]] or [np.nan]))
            kisi, sirt = med("kisi_skor"), med("sirt_skor")
            if np.isnan(kisi):          # eski analiz (yalnız kadin_skor): kafasız ve zayıf skorlu iz kadın sayılmaz
                woman = bool(bs) and float(np.median(bs)) >= HEADLESS_WOMAN
            else:
                woman = kisi >= KISI_ESIK and (sirt >= SIRT_ESIK or (bool(bs) and float(np.median(bs)) >= HEADLESS_WOMAN))
            woman = woman and len(tr["samples"]) >= HEADLESS_MIN_SAMPLES
            bodyg = "female" if woman else "male"   # male: kadına özgü sebepler yine çalışır
        for s in tr["samples"]:
            t = s["tags"] = dict(s["tags"])
            t.pop("no_humans", None)
            if "yas" in t and max(t.get("1boy", 0), t.get("1girl", 0)) >= FACE_SURE:
                continue            # bu karede yüz kesin
            if fg is not None:
                _set(t, fg)
            elif bodyg is not None:
                _set(t, bodyg)
            elif not (t.get("1boy", 0) >= MALE_TAG and t.get("1boy", 0) >= t.get("1girl", 0) + MALE_GAP):
                _set(t, "female")
