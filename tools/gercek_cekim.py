"""Tam analiz olmadan çekim sınırları (CPU): kare_fark.npy + kesme kuralı → WORK/cekim.json {fps, shots}.
Kural analizdekiyle aynı aile: fark ≥ video.SHOT_CUT ya da (≥ CUT_MIN ve önceki CUT_WIN karenin ortancasının
CUT_RATIO katı). Yanlış kesme düzeltmesi (_false_cut) ve kopya kare yok: tara tabanlı karar denemeleri için yaklaşık.
  python tools/gercek_cekim.py WORK --src VIDEO
"""
import argparse, json, sys
from pathlib import Path
import cv2
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kolaysansur.gercek.backend import CUT_MIN, CUT_RATIO, CUT_WIN  # noqa: E402
from kolaysansur.video import SHOT_CUT  # noqa: E402

p = argparse.ArgumentParser(); p.add_argument("work"); p.add_argument("--src"); a = p.parse_args()
w = Path(a.work); w.mkdir(parents=True, exist_ok=True)
src = a.src or json.loads((w / "analysis.json").read_text())["source"]
cap = cv2.VideoCapture(src); fps = cap.get(cv2.CAP_PROP_FPS) or 24.0
fp = w / "kare_fark.npy"
if fp.exists():
    d = np.load(fp)
else:
    prev, d = None, []
    while cap.grab():
        _, im = cap.retrieve()
        g = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (64, 36), interpolation=cv2.INTER_AREA).astype(np.float32)
        d.append(0.0 if prev is None else float(np.abs(g - prev).mean()))
        prev = g
    d = np.array(d, np.float32); np.save(fp, d)
shots = [[0, 0]]
for i in range(1, len(d)):
    med = float(np.median(d[max(0, i - CUT_WIN):i]))   # video._segment_stream ile aynı
    if d[i] > SHOT_CUT or (d[i] >= CUT_MIN and d[i] >= CUT_RATIO * max(med, 1.0)):
        shots[-1][1] = i - 1; shots.append([i, i])
    shots[-1][1] = i
(w / "cekim.json").write_text(json.dumps({"fps": fps, "source": str(Path(src).resolve()), "shots": shots}))
print(len(shots), "çekim")
