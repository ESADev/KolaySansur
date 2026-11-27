"""Yalnız tara.npz + cekim.json ile atlama aralıkları (tam analiz/JoyTag yok). video.decide'daki tara bloğunun
dondurulmuş eşleri; yeni bölümlerde genelleme ölçümü için. Cinsiyet kapısı yok (analiz yok).
  python tools/gercek_tara_karar.py WORK [GT.json]
"""
import json, sys
from bisect import bisect_right
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kolaysansur.video as V  # noqa: E402


def karar(w: Path, seq_gap=V.SEQ_GAP, K=None, maxdur=None):
    K = V.KOMSU_K if K is None else K
    maxdur = V.KOMSU_MAXDUR if maxdur is None else maxdur
    c = json.loads((w / "cekim.json").read_text())
    fps, shots = c["fps"], c["shots"]
    seeds, span = V._tara_seeds({"shots": shots}, w / "tara.npz", {})
    S = set(seeds)
    for n in list(seeds):
        for d in range(1, K + 1):
            for j in (n - d, n + d):
                if 0 <= j < len(shots) and (shots[j][1] + 1 - shots[j][0]) / fps <= maxdur:
                    S.add(j)
    def rng(n):
        a, b = shots[n]
        if n in span and (b + 1 - a) / fps > V.TARA_LONG:
            p = int(V.TARA_SPAN_PAD * fps)
            a, b = max(a, span[n][0] - p), min(b, span[n][1] + p)
        return [a / fps, (b + 1) / fps]
    iv = sorted(rng(n) for n in S)
    # sekans birleştirme yalnız tohumlar arasında (komşular değil), decide ile aynı
    sd = sorted(rng(n) for n in seeds)
    for p, q in zip(sd, sd[1:]):
        if 0 < q[0] - p[1] <= seq_gap:
            iv.append([p[1], q[0]])
    iv.sort(); m = []
    for a, b in iv:
        if m and a <= m[-1][1] + 1e-6:
            m[-1][1] = max(m[-1][1], b)
        else:
            m.append([a, b])
    return m, seeds


if __name__ == "__main__":
    w = Path(sys.argv[1])
    m, seeds = karar(w)
    print(f"{len(seeds)} tohum çekim, {sum(b - a for a, b in m):.0f} sn atlama, {len(m)} aralık")
    if len(sys.argv) > 2:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from gercek_atlama_olc import olc
        olc(m, json.load(open(sys.argv[2])))
    else:
        for a, b in m:
            print(f"  {int(a // 60)}:{a % 60:04.1f}-{int(b // 60)}:{b % 60:04.1f}")
