"""Bir bölümün kararlarını gözle denetlemek için kontak sayfası üretir.
  python tools/review.py out/arsiv/anime_2026-11/cg/e03 hafif   → <work>/review_<lv>_sahne_NN.jpg, review_<lv>_iz_NN.jpg
Sahne: aralığın ortasındaki kare. İz: izin ortasındaki kare, karartılacak maske kırmızı.
"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval import sheets  # noqa: E402

work, lv = Path(sys.argv[1]), sys.argv[2]
an = json.loads((work / "analysis.json").read_text())
dec = json.loads((work / f"decision_{lv}.json").read_text())
cap = cv2.VideoCapture(an["source"])
fps = an["fps"]
tmp = work / "review_tmp"
tmp.mkdir(exist_ok=True)


def grab(idx):
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, f = cap.read()
    return f if ok else np.zeros((an["height"], an["width"], 3), np.uint8)


items = []
for n, s in enumerate(dec["scenes"]):
    idx = (s["start_frame"] + s["end_frame"]) // 2
    p = tmp / f"s{n:03d}.jpg"
    cv2.imwrite(str(p), grab(idx))
    items.append((str(p), [f"{s['start']:.0f}s {s['action']}", ", ".join(s["reasons"][:2])]))
for f in work.glob(f"review_{lv}_*.jpg"):
    f.unlink()
if items:
    sheets(items, work / f"review_{lv}_sahne", cols=6, rows=4)

items = []
for tid, t in sorted(dec["flagged_tracks"].items(), key=lambda x: x[1]["first"]):
    frames = [i for i in range(t["first"], t["last"] + 1)
              if any(c["track"] == int(tid) for c in an["frames"][i].get("chars", []))]
    idx = frames[len(frames) // 2]
    img = grab(idx)
    k = [c["track"] for c in an["frames"][idx]["chars"]].index(int(tid)) + 1
    lab = cv2.imread(str(work / "masks" / f"{idx:06d}.png"), cv2.IMREAD_GRAYSCALE)
    m = cv2.resize((lab == k).astype(np.uint8), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    img[m] = (img[m] * 0.5 + np.array([0, 0, 255]) * 0.5).astype(np.uint8)
    p = tmp / f"t{tid}.jpg"
    cv2.imwrite(str(p), img)
    items.append((str(p), [f"{idx / fps:.0f}s iz{tid} {t['gender']}", ", ".join(t["reasons"][:2])]))
if items:
    print(sheets(items, work / f"review_{lv}_iz", cols=6, rows=4))
