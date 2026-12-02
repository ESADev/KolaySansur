"""Bölümün atlamaları için kare ızgarası: her atlama aralığından baş / orta / son kaynak karesi + süre ve sebep.

Neden (hafıza batch-atlama-raporu): toplu işte yanlış atlamaları kullanıcıdan önce görmek. Yalnız denetleyici içindir
(atlanan içerik kullanıcıya gösterilmez).
  python tools/atlama_izgara.py <WORK> [karar.json] [-o çıktı_öneki] [--satir 8]
Çıktı: <önek>_NN.jpg (her satır bir atlama), <önek>.txt (liste).
"""
import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("work")
ap.add_argument("karar", nargs="?")
ap.add_argument("-o", "--out")
ap.add_argument("--satir", type=int, default=8)
x = ap.parse_args()
W = Path(x.work)
kp = Path(x.karar) if x.karar else W / "decision_kadin.json"
d = json.loads(kp.read_text())
ap_ = W / "klip.mkv"           # bolum_izle kaynağa bağ kurar; bağ kırıksa analysis.json'daki "source" (başta)
if ap_.exists():
    src = str(ap_)
else:
    import re
    with open(W / "analysis.json") as f_:
        src = re.search(r'"source": "([^"]+)"', f_.read(1 << 20)).group(1)
out = Path(x.out) if x.out else W / "atlamalar"
sk = sorted((s for s in d["scenes"] if s.get("action") == "skip"), key=lambda s: s["start"])
# Bitişik atlamalar tek satır (sebepleri birleşir)
bir: list[dict] = []
for s in sk:
    if bir and s["start"] <= bir[-1]["end"] + 0.5:
        bir[-1]["end"] = max(bir[-1]["end"], s["end"])
        bir[-1]["reasons"] = sorted(set(bir[-1]["reasons"]) | set(s.get("reasons", [])))
    else:
        bir.append({"start": s["start"], "end": s["end"], "reasons": list(s.get("reasons", []))})
cap = cv2.VideoCapture(src)
fmt = lambda t: f"{int(t // 60)}:{t % 60:04.1f}"
satirlar, txt = [], []
for k, s in enumerate(bir):
    a, b = s["start"], s["end"]
    ims = []
    for t in (a + 0.3, (a + b) / 2, max(a, b - 0.3)):
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, im = cap.read()
        im = cv2.resize(im, (320, 180)) if ok else np.zeros((180, 320, 3), np.uint8)
        ims.append(im)
    bant = np.zeros((180, 360, 3), np.uint8)
    sat = [f"#{k} {fmt(a)}-{fmt(b)}", f"{b - a:.1f} sn"] + [r[:40] for r in s["reasons"][:5]]
    for j, l in enumerate(sat):
        cv2.putText(bant, l, (6, 22 + 22 * j), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1)
    satirlar.append(np.hstack([bant] + ims))
    txt.append(f"#{k}\t{fmt(a)}\t{fmt(b)}\t{b - a:.1f}\t{', '.join(s['reasons'])}")
for n, i in enumerate(range(0, len(satirlar), x.satir)):
    cv2.imwrite(f"{out}_{n:02d}.jpg", np.vstack(satirlar[i:i + x.satir]))
Path(f"{out}.txt").write_text("\n".join(txt) + "\n")
print(f"{len(bir)} atlama, toplam {sum(s['end'] - s['start'] for s in bir):.0f} sn → {out}_NN.jpg", file=sys.stderr)
