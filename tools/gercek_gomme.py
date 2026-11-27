"""Var olan gerçek mod analizine iz başına SigLIP2 görüntü gömmesi ekler (WORK/iz_gomme.npz); analiz yeniden çalışmaz.

Karşılıklı çekimde arkadan görünen kişiyi ters çekimdeki yüzlü haline bağlamak için (gercek/prep.py _reverse_shot).
Renk histogramı kadın saçı ile koyu takım/sarı erkek saçını ayıramadı (YAPILACAKLAR). Kırpım maskeli: kişinin
maskesi dışı griye boyanır (kutu ters çekimde karşıdaki kişiyi de içeriyor). İz başına en çok GOMME_N örnek, ortalama.
  python tools/gercek_gomme.py out/gercek/mentalist_klip
"""
import json, sys, time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kolaysansur.gercek.gender import BodyGender, crop_box  # noqa: E402

GOMME_N = 4
work = Path(sys.argv[1])
a = json.loads((work / "analysis.json").read_text())
frames = a["frames"]
want = defaultdict(list)
for tid, tr in a["tracks"].items():
    sm = tr["samples"]
    for x in sm[:: max(1, len(sm) // GOMME_N)][:GOMME_N]:
        want[x["frame"]].append(tid)
bg = BodyGender()
acc: dict = defaultdict(list)
cap = cv2.VideoCapture(a["source"])
last, fi, t0 = max(want), 0, time.time()
crops, owners = [], []


def flush():
    global crops, owners
    if crops:
        for tid, e in zip(owners, bg.embed(crops)):
            acc[tid].append(e)
    crops, owners = [], []


while fi <= last:
    if not cap.grab():
        break
    if fi in want:
        _, img = cap.retrieve()
        H, W = img.shape[:2]
        fu = frames[fi].get("dup", fi)
        chars = frames[fu]["chars"]
        mk = cv2.imread(str(work / "masks" / f"{fu:06d}.png"), cv2.IMREAD_GRAYSCALE)
        if mk is not None:
            for tid in want[fi]:
                k = [i for i, c in enumerate(chars) if str(c["track"]) == tid]
                if not k:
                    continue
                m = cv2.resize((mk == k[0] + 1).astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST).astype(bool)
                ys, xs = np.nonzero(m)
                if len(xs) < 200:
                    continue
                x1, y1, x2, y2 = crop_box((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1), W, H)
                c = img[y1:y2, x1:x2].copy()
                c[~m[y1:y2, x1:x2]] = 128
                crops.append(c)
                owners.append(tid)
        if len(crops) >= 64:
            flush()
        if fi % 5000 == 0:
            print(f"\r  {fi}/{last} kare, {len(acc)} iz, {time.time() - t0:.0f} sn", end="", file=sys.stderr)
    fi += 1
flush()
tids = sorted(acc, key=int)
emb = np.stack([np.mean(acc[t], 0) for t in tids]).astype(np.float32)
emb /= np.linalg.norm(emb, axis=1, keepdims=True) + 1e-9
np.savez(work / "iz_gomme.npz", tids=np.array(tids), emb=emb.astype(np.float16))
print(f"\n{len(tids)} iz, {time.time() - t0:.0f} sn")
