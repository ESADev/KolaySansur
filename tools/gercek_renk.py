"""Var olan gerçek mod analizine iz başına renk histogramı ekler (tracks[t]['renk']); analiz yeniden çalışmaz.

Karşılıklı çekimde (omuz üstü) öndeki kişi arkadan görünür: yüzü yok, beden skoru saç/omuzdan yanılıyor (Mentalist 4:30
Jane'in kıvırcık saçı 'kadın', kadının bulanık sarı saçı 'erkek'). Aynı kişi ters çekimde yüzüyle görünür; HSV
histogramı (saç + giysi) bu eşleşmeyi taşır (gercek/prep.py _reverse_shot). Örnek karelerinden en çok RENK_N tanesi,
maske içi HSV 12x4x4 histogramı, ortalama. CPU, sıralı okuma. analysis.json önce analysis.json.renk_bak'a kopyalanır.
  python tools/gercek_renk.py out/gercek/mentalist_klip
"""
import json, shutil, sys, time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

RENK_N = 6
work = Path(sys.argv[1])
a = json.loads((work / "analysis.json").read_text())
frames = a["frames"]
want = defaultdict(list)
for tid, tr in a["tracks"].items():
    sm = tr["samples"]
    for x in sm[:: max(1, len(sm) // RENK_N)][:RENK_N]:
        want[x["frame"]].append(tid)
acc: dict = defaultdict(list)
cap = cv2.VideoCapture(a["source"])
last, fi, t0 = max(want), 0, time.time()
while fi <= last:
    if not cap.grab():
        break
    if fi in want:
        _, img = cap.retrieve()
        fu = frames[fi].get("dup", fi)
        chars = frames[fu]["chars"]
        mk = cv2.imread(str(work / "masks" / f"{fu:06d}.png"), cv2.IMREAD_GRAYSCALE)
        if mk is not None:
            small = cv2.resize(img, (mk.shape[1], mk.shape[0]), interpolation=cv2.INTER_AREA)
            hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
            for tid in want[fi]:
                k = [i for i, c in enumerate(chars) if str(c["track"]) == tid]
                if not k:
                    continue
                m = (mk == k[0] + 1).astype(np.uint8)
                if m.sum() < 50:
                    continue
                h = cv2.calcHist([hsv], [0, 1, 2], m, [12, 4, 4], [0, 180, 0, 256, 0, 256]).flatten()
                acc[tid].append(h / h.sum())
        if fi % 5000 == 0:
            print(f"\r  {fi}/{last} kare, {time.time() - t0:.0f} sn", end="", file=sys.stderr)
    fi += 1
for tid, hs in acc.items():
    a["tracks"][tid]["renk"] = [round(float(v), 4) for v in np.mean(hs, 0)]
shutil.copy(work / "analysis.json", work / "analysis.json.renk_bak")
tmp = work / "analysis.json.tmp"
tmp.write_text(json.dumps(a))
tmp.replace(work / "analysis.json")
print(f"\n{len(acc)} iz, {time.time() - t0:.0f} sn")
