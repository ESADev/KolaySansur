"""Var olan gerçek mod analizinde komşudan gelen yüz örneklerini temizler (analiz yeniden çalışmaz).

Yüz, kafa kutusu üzerinden kişiye atanıyordu; kafa kutusu maske örtüşmesiyle atandığı için yan yana duranlarda
komşunun yüzü bu kişiye geçebiliyordu (GoT 2422: Sansa'nın sırtında Arya'nın yüzü → kimlik kümesi Arya → çocuk
sayılıp açılıyordu). Yeni analizde gercek/analyze.py FACE_IN_MASK şartı var. Bu araç eski analizde yüz kutusunun
maske içindeki payı < FACE_IN_MASK olan örneklerden yüz bilgisini (yas, child, ccip) siler. Rastgele 300 örnekte
oran ~%1. analysis.json önce analysis.json.yuz_bak'a kopyalanır.
  python tools/gercek_yuz_maske.py out/gercek/got_s01e01
"""
import json, shutil, sys, time
from collections import defaultdict
from pathlib import Path

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kolaysansur import gpu  # noqa: E402
gpu.install()
from kolaysansur.gercek.analyze import FACE_IN_HEAD, FACE_IN_MASK, _inside  # noqa: E402
from kolaysansur.gercek.face import Faces  # noqa: E402

work = Path(sys.argv[1])
a = json.loads((work / "analysis.json").read_text())
frames = a["frames"]
want = defaultdict(list)
for tid, tr in a["tracks"].items():
    for s in tr["samples"]:
        if "yas" in s["tags"]:
            want[s["frame"]].append((tid, s))
F = Faces()
cap = cv2.VideoCapture(a["source"])
last, fi, n, bad, t0 = max(want), 0, 0, 0, time.time()
while fi <= last:
    if not cap.grab():
        break
    if fi in want:
        _, img = cap.retrieve()
        H, W = img.shape[:2]
        fu = frames[fi].get("dup", fi)
        chars = frames[fu]["chars"]
        mk = cv2.imread(str(work / "masks" / f"{fu:06d}.png"), cv2.IMREAD_GRAYSCALE)
        faces = F.detect(img)
        for tid, s in want[fi]:
            k = [i for i, c in enumerate(chars) if str(c["track"]) == tid]
            if mk is None or not k:
                continue
            mine = [f for f in faces if any(_inside(f[0], hb) >= FACE_IN_HEAD for hb in chars[k[0]]["heads"])]
            if not mine:
                continue
            x1, y1, x2, y2 = (int(round(v)) for v in max(mine, key=lambda f: (f[0][2] - f[0][0]) * (f[0][3] - f[0][1]))[0])
            sx, sy = mk.shape[1] / W, mk.shape[0] / H
            r = mk[max(int(y1 * sy), 0):max(int(y2 * sy), 1), max(int(x1 * sx), 0):max(int(x2 * sx), 1)] == k[0] + 1
            n += 1
            if r.size and r.mean() < FACE_IN_MASK:
                bad += 1
                for key in ("yas", "child"):
                    s["tags"].pop(key, None)
                s.pop("ccip", None)
                s["yuz_komsu"] = True
        if fi % 2000 == 0:
            print(f"\r  {fi}/{last} kare, {n} örnek, {bad} komşu, {time.time() - t0:.0f} sn", end="", file=sys.stderr)
    fi += 1
shutil.copy(work / "analysis.json", work / "analysis.json.yuz_bak")
tmp = work / "analysis.json.tmp"
tmp.write_text(json.dumps(a))
tmp.replace(work / "analysis.json")
print(f"\n{n} yüz örneği, {bad} komşu yüzü silindi, {time.time() - t0:.0f} sn")
