"""Var olan gerçek mod analizine bedenden kadın skoru (tags['kadin_skor']) (ve kisi_skor, sirt_skor) ekler; analiz yeniden çalışmaz.

Kişi kutusu kare maskesinden (masks/NNNNNN.png, değer = karedeki sıra + 1) çıkar, kırpım gercek/gender.py ile
aynı (%8 pay, ham). analysis.json önce analysis.json.bak'a kopyalanır.
  python tools/gercek_cinsiyet.py out/gercek/mentalist_klip
"""
import json, shutil, sys, time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kolaysansur.gercek.gender import BodyGender, crop_box  # noqa: E402

work = Path(sys.argv[1])
a = json.loads((work / "analysis.json").read_text())
want = defaultdict(list)          # kare → [(iz, örnek)]
for tid, tr in a["tracks"].items():
    for s in tr["samples"]:
        if "cocuk_skor" not in s["tags"]:
            want[s["frame"]].append((tid, s))
if not want:
    print("hepsi hazır")
    sys.exit()
bg = BodyGender()
cap = cv2.VideoCapture(a["source"])
last, fi, n, t0 = max(want), 0, 0, time.time()
while fi <= last:
    if not cap.grab():
        break
    if fi in want:
        _, img = cap.retrieve()
        H, W = img.shape[:2]
        mk = cv2.imread(str(work / "masks" / f"{fi:06d}.png"), cv2.IMREAD_GRAYSCALE)
        chars = a["frames"][fi]["chars"]
        boxes, smps = [], []
        for tid, s in want[fi]:
            idx = [k for k, c in enumerate(chars) if str(c["track"]) == tid]
            if mk is None or not idx:
                continue
            m = cv2.resize((mk == idx[0] + 1).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST)
            ys, xs = np.nonzero(m)
            if len(xs) < 50:
                continue
            boxes.append((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
            smps.append(s)
        for s, v in zip(smps, bg(img, boxes)):
            s["tags"].update(v)
            n += 1
        if n and fi % 500 == 0:
            print(f"\r  {fi}/{last} kare, {n} örnek, {time.time() - t0:.0f} sn", end="", file=sys.stderr)
    fi += 1
shutil.copy(work / "analysis.json", work / "analysis.json.bak")
tmp = work / "analysis.json.tmp"
tmp.write_text(json.dumps(a))
tmp.replace(work / "analysis.json")
print(f"\n{n} örnek, {time.time() - t0:.0f} sn")
