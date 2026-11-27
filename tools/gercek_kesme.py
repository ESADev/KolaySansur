"""Var olan gerçek mod analizinde kaçırılmış çekim kesmelerini bulup çekimleri ve izleri böler (analiz yeniden çalışmaz).

Anime eşiği (video.SHOT_CUT = 28, 64x36 gri ortalama mutlak fark) canlı çekimde aynı paletli karşılıklı çekimleri
kaçırıyordu: GoT 22:00 Ned ↔ Catelyn kesmeleri 24.5-26.4, çekim içi fark < 3. Takip (Cutie) çekim içinde yaydığı için
Catelyn'in maskesi Ned'in karelerine taşınıyordu (kullanıcı: "Eddard Stark'ın kolu sansürlenip duruyor").
Kural (gercek/backend.py shot_cut ile aynı): fark ≥ CUT_MIN ve önceki CUT_WIN karenin ortancasının CUT_RATIO katı.
GoT'ta rastgele 24 adaydan 22'si gerçek kesme (2'si hızlı hareket: yanlış bölme yalnız izi ikiye ayırır).

  python tools/gercek_kesme.py out/gercek/got_s01e01        # kare_fark.npy yoksa hesaplar; analysis.json.kesme_bak
"""
import json, shutil, sys
from bisect import bisect_right
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kolaysansur.gercek.backend import CUT_MIN, CUT_RATIO, CUT_WIN  # noqa: E402

work = Path(sys.argv[1])
a = json.loads((work / "analysis.json").read_text())
fp = work / "kare_fark.npy"
if fp.exists():
    d = np.load(fp)
else:
    cap, prev, d = cv2.VideoCapture(a["source"]), None, []
    while cap.grab():
        _, im = cap.retrieve()
        g = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (64, 36), interpolation=cv2.INTER_AREA).astype(np.float32)
        d.append(255.0 if prev is None else float(np.abs(g - prev).mean()))
        prev = g
    d = np.array(d, np.float32)
    np.save(fp, d)

starts = {s[0] for s in a["shots"]}
cuts = []
for i in range(1, min(len(d), a["frames_total"])):
    if i in starts or d[i] < CUT_MIN:
        continue
    if d[i] >= CUT_RATIO * max(float(np.median(d[max(0, i - CUT_WIN):i])), 1.0):
        cuts.append(i)
print(f"{len(cuts)} yeni kesme")
if not cuts:
    sys.exit()

shutil.copy(work / "analysis.json", work / "analysis.json.kesme_bak")
frames, tracks = a["frames"], a["tracks"]
# Kopya kare kesmeyi aşamaz: kesmeden sonraki kare kesmeden önceki bir kareye bağlıysa bağ kopar
for c in cuts:
    f = c
    while f < len(frames) and frames[f].get("dup", f) < c:
        frames[f].pop("dup", None)
        f += 1
new_starts = sorted(starts | set(cuts))
a["shots"] = [[s, (new_starts[k + 1] - 1) if k + 1 < len(new_starts) else a["frames_total"] - 1]
              for k, s in enumerate(new_starts)]
shot_of = lambda f: bisect_right(new_starts, f) - 1  # noqa: E731
nxt = max(map(int, tracks)) + 1
n_split = 0
for tid in list(tracks):
    tr = tracks[tid]
    inner = [c for c in cuts if tr["first"] < c <= tr["last"]]
    if not inner:
        tr["shot"] = shot_of(tr["first"])
        continue
    bounds = [tr["first"]] + inner + [tr["last"] + 1]
    for k in range(len(bounds) - 1):
        lo, hi = bounds[k], bounds[k + 1]
        new = tid if k == 0 else str(nxt)
        if k:
            nxt += 1
        seen = [f for f in range(lo, hi) if any(str(ch["track"]) == tid for ch in frames[f].get("chars", []))]
        if k:
            for f in seen:
                for ch in frames[f].get("chars", []):
                    if str(ch["track"]) == tid:
                        ch["track"] = int(new)
        smp = [x for x in tr["samples"] if lo <= x["frame"] < hi]
        if not seen and not smp:
            continue
        part = {"shot": shot_of(lo), "first": seen[0] if seen else lo, "last": seen[-1] if seen else hi - 1,
                "samples": smp}
        if k == 0:
            first_part = part
        else:
            tracks[new] = part
            n_split += 1
    tr.update(first_part)
# Örneği olmayan parça (kesmeden sonra 6 kareden kısa) iz olarak kalır, işaretlenmez. Kareden silinmez: maske
# dosyasında değer = karakter sırası + 1, silmek sırayı kaydırır.
for s in a["scene_samples"]:
    s["shot"] = shot_of(s["frame"])
tmp = work / "analysis.json.tmp"
tmp.write_text(json.dumps(a))
tmp.replace(work / "analysis.json")
print(f"{len(a['shots'])} çekim, {n_split} iz parçası eklendi")
