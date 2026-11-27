"""WORK/vlm.json çekim puanlarını GT olaylarına karşı değerlendirir (AUC, olay başına maks, en yüksek temizler).
  python tools/gercek_vlm_deg.py got_s01e01 theboys_s01e01
Pozitif: çekim ortası bir GT olayının içinde; negatif: tüm olay/kısmi aralıklarının ±3 sn dışı.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def auc(p, n):
    p, n = np.asarray(p), np.asarray(n)
    if not len(p) or not len(n):
        return float("nan")
    return float(((p[:, None] > n[None]).sum() + 0.5 * (p[:, None] == n[None]).sum()) / (len(p) * len(n)))


def degerlendir(ad):
    w = ROOT / "out/gercek" / ad
    gt = json.loads((ROOT / "research/gercek/gt" / f"{ad}.json").read_text())
    ev, kis = gt["olaylar"], gt.get("kismi", [])
    S = {int(k): r for k, r in json.loads((w / "vlm.json").read_text()).items() if k.isdigit()}

    def olay(t):
        return next((e for e in ev if e["t"][0] <= t <= e["t"][1]), None)

    def yakin(t):
        return any(e["t"][0] - 3 <= t <= e["t"][1] + 3 for e in ev) or any(a - 3 <= t <= b + 3 for a, b in kis)

    print("==", ad, len(S), "çekim")
    for k in ("opus", "ic"):
        pos = [r[k] for r in S.values() if olay(r["t"])]
        neg = sorted(((r[k], r["t"]) for r in S.values() if not olay(r["t"]) and not yakin(r["t"])), reverse=True)
        print(f"  {k:4s} AUC {auc(pos, [v for v, _ in neg]):.3f}  poz {len(pos)} (≥.5: {sum(v >= .5 for v in pos)})  "
              f"neg {len(neg)} (≥.5: {sum(v >= .5 for v, _ in neg)})  en yüksek neg:",
              ", ".join(f"{int(t) // 60}:{int(t) % 60:02d}={v:.2f}" for v, t in neg[:6]))
    for e in ev:
        rs = [r for r in S.values() if e["t"][0] <= r["t"] <= e["t"][1]]
        if rs:
            print(f"   olay {e['t'][0] // 60}:{e['t'][0] % 60:02d} {e['kat']:7s} çekim {len(rs):3d}",
                  {k: round(max(r[k] for r in rs), 2) for k in ("opus", "ic")}, e["not"][:40])


if __name__ == "__main__":
    for ad in sys.argv[1:]:
        degerlendir(ad)
