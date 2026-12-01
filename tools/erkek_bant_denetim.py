"""Görünür (atlanmayan) bölümlerde bantsız kalmış olası iç çamaşırlı/çıplak gövdeli erkek izlerini listeler + kare tablosu.

Neden (1 Ara 2026, BB S01E01): bant kaçakları (külot "etek" sanıldı, ters ışık, bölünmüş iz) tek tek elle bulundu.
Aday: kadın diye işaretlenmemiş, avret.Serit'e göre hiç açık değil, JoyTag topless_male/male_underwear/briefs ortancası
≥ ESIK ve çekimin VLM ic (yalnız iç çamaşırı) ≥ VLM_ESIK. Tablo KAYNAK kareden (karartmasız): yalnız denetleyici bakar.

2. sınıf: alt gövde kanıtlı çekimlerde açık iz ama alt yarısı < KS_DENETIM_ORTUM (0.5) karartılı (bant kayık/bölünmüş).

Kullanım: python tools/erkek_bant_denetim.py WORK [TABLO.jpg] [ESIK=0.08] [VLM_ESIK=0.2]
"""
import json, sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, ".")
from kolaysansur.gercek import avret as A          # noqa: E402
from kolaysansur.video import _Masks               # noqa: E402


def main():
    w = Path(sys.argv[1])
    tablo = sys.argv[2] if len(sys.argv) > 2 else None
    esik = float(sys.argv[3]) if len(sys.argv) > 3 else 0.08
    vesik = float(sys.argv[4]) if len(sys.argv) > 4 else 0.2
    an = json.loads((w / "analysis.json").read_text()); f = an["fps"]
    vl = json.loads((w / "vlm.json").read_text()) if (w / "vlm.json").exists() else {}
    s = A.Serit(an, A.oku(w), _Masks(w), vl)
    d = json.loads((w / "decision_kadin.json").read_text())
    sk = [(x["start_frame"], x["end_frame"]) for x in d["scenes"] if x["action"] == "skip"]
    fl = set(d["flagged_tracks"])
    med = lambda tr, k: float(np.median([x["tags"].get(k, 0) for x in tr["samples"]]))
    aday = []
    for t, tr in an["tracks"].items():
        if not tr.get("samples") or t in fl or any(s.acik.get(t, [False])) or t in getattr(s, "tam", set()) or (t not in s.iz and t in getattr(s, "vlm_ac", set())):
            continue
        fr = tr["samples"][len(tr["samples"]) // 2]["frame"]
        if any(x <= fr <= y for x, y in sk):
            continue
        sk_ = max(med(tr, k) for k in ("topless_male", "male_underwear", "briefs"))
        ic = vl.get(str(tr["shot"]), {}).get("ic", 0)
        if sk_ >= esik and ic >= vesik:
            aday.append((tr["shot"], t, fr, round(sk_, 2), round(ic, 2)))
    aday.sort()
    # 2. sınıf (1 Ara v4 dersi): iz AÇIK ama bant kaymış / kişi parçalara bölünmüş. Alt gövde kanıtlı (ALT_ETIKET ≥ ALT_ESIK)
    # çekimlerde çıplak gövdeli her izin her örneğinde, maskesinin alt yarısının ne kadarı karartılıyor? < ORTUM → aday.
    ortum = float(__import__("os").environ.get("KS_DENETIM_ORTUM", "0.5"))
    alt = lambda x: max(x["tags"].get(k, 0) for k in A.ALT_ETIKET)
    kanit = {tr["shot"] for t, tr in an["tracks"].items() if t not in fl and any(alt(x) >= A.ALT_ESIK for x in tr.get("samples", []))}
    kayik = []
    for t, tr in an["tracks"].items():
        if t in fl or tr["shot"] not in kanit or not tr.get("samples"):
            continue
        if max(med(tr, k) for k in ("topless_male", "male_underwear", "briefs", "shirtless")) < esik:
            continue
        for x in tr["samples"]:
            i = x["frame"]
            if any(a_ <= i <= b_ for a_, b_ in sk):
                continue
            src = an["frames"][i].get("dup", i)
            chars = an["frames"][src].get("chars", [])
            k = next((j for j, c in enumerate(chars) if str(c["track"]) == t), None)
            lab = s.masks(src)
            if k is None or lab is None:
                continue
            m = lab == k + 1
            ys = np.where(m.any(1))[0]
            if len(ys) < 4:
                continue
            m[: (ys[0] + ys[-1]) // 2] = False          # yalnız alt yarı (bel-diz bölgesini içerir)
            for j in range(max(0, i - 8), i):
                s.at(j)
            o = s.at(i)
            pay = 0.0 if o is None else float((o & m).sum()) / max(1, int(m.sum()))
            if pay < ortum and m.sum() > 2000:
                kayik.append((tr["shot"], t, i, round(pay, 2), round(alt(x), 2)))
    kayik.sort()
    print("kayık/eksik bant", len(kayik))
    for sh, t, i, p_, a_ in kayik[:40]:
        print(f"  çekim {sh} iz {t} {int(i / f // 60)}:{i / f % 60:04.1f} alt yarı örtüm {p_} alt etiket {a_}")
    aday += [(sh, t, i, p_, a_) for sh, t, i, p_, a_ in kayik]
    print("aday", len(aday))
    for sh, t, fr, a_, b_ in aday:
        print(f"  çekim {sh} iz {t} {int(fr / f // 60)}:{fr / f % 60:04.1f} etiket {a_} vlm_ic {b_}")
    if tablo and aday:
        cap = cv2.VideoCapture(an["source"]); ims = []
        for sh, t, i, a_, b_ in aday[:36]:
            cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, im = cap.read()
            if not ok:
                continue
            im = cv2.resize(im, (256, 144))
            cv2.putText(im, f"{sh} {i / f:.0f}", (3, 14), 0, 0.45, (0, 255, 255), 1); ims.append(im)
        while len(ims) % 6:
            ims.append(np.zeros_like(ims[0]))
        cv2.imwrite(tablo, np.vstack([np.hstack(ims[k:k + 6]) for k in range(0, len(ims), 6)]))


if __name__ == "__main__":
    main()
