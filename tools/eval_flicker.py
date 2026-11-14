"""Karartma titremesi ölçümü (video üretmeden, küçük maske çözünürlüğünde).

Doğru maske etiketi yok; izleyicinin gördüğü iki hata doğrudan sayılır:
  açılma : önceki VE sonraki karede kapalı olup bu karede açık kalan pikseller (bacak bir anlığına görünür)
  taşma  : yalnız bu karede kararan, iki komşuda da olmayan pikseller (kuşak bir anlığına kararır)
Komşu = aynı sahnedeki önceki/sonraki kare. Değerler kararan ortalama alana oranlanır (%).

    python tools/eval_flicker.py <analiz klasörü> [seviye] [--kareler a-b,c-d] [--yontem ad,...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kolaysansur import video as V  # noqa: E402

METHODS = {}


def method(fn):
    METHODS[fn.__name__] = fn
    return fn


def _heads_small(analysis, i, sx, sy):
    f = analysis["frames"][i]
    f = analysis["frames"][f["dup"]] if "dup" in f else f
    return [(x1 * sx, y1 * sy, x2 * sx, y2 * sy) for c in f.get("chars", []) for x1, y1, x2, y2 in c["heads"]]


def _cut_heads(r, heads):
    h, w = r.shape
    for x1, y1, x2, y2 in heads:
        r[int(max(y1, 0)):int(min(y2, h)), int(max(x1, 0)):int(min(x2, w))] = False
    return r


@method
def ham(analysis, flagged, work):
    """Yumuşatmasız: işaretli izlerin kendi maskesi + 8 karelik boşluk doldurma, iz kafası düşülür."""
    plan = V._frame_plan(analysis, flagged, work)
    masks = V._Masks(work)
    mw, mh = analysis["mask_size"]
    sx, sy = mw / analysis["width"], mh / analysis["height"]

    def region(i):
        r = np.zeros((mh, mw), bool)
        for _, cur, _, heads in plan.get(i, []):
            m = np.isin(masks(cur[0]), cur[1])
            r |= _cut_heads(m, [(x1 * sx, y1 * sy, x2 * sx, y2 * sy) for x1, y1, x2, y2 in heads])
        return r
    return region


@method
def mevcut(analysis, flagged, work):
    """Şu anki render: komşu oylama (küçülme/büyüme) + karedeki tüm kafalar düşülür."""
    plan = V._frame_plan(analysis, flagged, work)
    masks = V._Masks(work)
    mw, mh = analysis["mask_size"]
    sx, sy = mw / analysis["width"], mh / analysis["height"]

    def region(i):
        r = np.zeros((mh, mw), bool)
        for mode, cur, nb, _ in plan.get(i, []):
            r |= V._plan_mask(masks, mode, cur, nb)
        return _cut_heads(r, _heads_small(analysis, i, sx, sy))
    return region


@method
def kutu(analysis, flagged, work):
    """mevcut + kutu öncülü: grubun kutusu komşu karelerin (±2) kutularının medyanıyla tahmin edilir,
    maske tahmini kutunun %15 genişletilmişinin dışına taşamaz (ani büyümeyi keser). Offline olduğumuz
    için Kalman yerine iki yönlü medyan (gelecek kareler de biliniyor)."""
    plan = V._frame_plan(analysis, flagged, work)
    masks = V._Masks(work)
    mw, mh = analysis["mask_size"]
    sx, sy = mw / analysis["width"], mh / analysis["height"]
    base = mevcut(analysis, flagged, work)
    n = analysis["frames_total"]
    boxes = {}

    def box(i):
        if i not in boxes:
            r = np.zeros((mh, mw), bool)
            for _, cur, _, _ in plan.get(i, []):
                r |= np.isin(masks(cur[0]), cur[1])
            ys, xs = np.nonzero(r)
            boxes[i] = (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else None
        return boxes[i]

    def region(i):
        r = base(i)
        nb = [box(j) for j in range(max(0, i - 2), min(n, i + 3)) if j != i and box(j) is not None]
        if len(nb) < 2 or not r.any():
            return r
        b = np.median(np.array(nb, float), 0)
        pw, ph = (b[2] - b[0]) * 0.15, (b[3] - b[1]) * 0.15
        keep = np.zeros_like(r)
        keep[int(max(0, b[1] - ph)):int(min(mh, b[3] + ph + 1)), int(max(0, b[0] - pw)):int(min(mw, b[2] + pw + 1))] = True
        return r & keep
    return region


def _regions_method(temporal, clean=True):
    def fn(analysis, flagged, work):
        from kolaysansur.stabilize import cached_fill
        plan = V._frame_plan(analysis, flagged, work)
        masks = V._Masks(work)
        fill = cached_fill(analysis, flagged, masks, work, LEVEL[0], True)
        R = V._Regions(analysis, plan, fill, masks, temporal=temporal)
        if not clean:
            R.raw = lambda i, R=R: (lambda src: (sum((V._plan_mask(masks, *e[:3]) for e in plan.get(i, [])),
                                                     np.zeros(R.shape, bool)) | fill.get(src, np.zeros(R.shape, bool))))(
                analysis["frames"][i].get("dup", i))
        mw, mh = analysis["mask_size"]
        sx, sy = mw / analysis["width"], mh / analysis["height"]
        return lambda i: _cut_heads(R.at(i).copy(), _heads_small(analysis, i, sx, sy))
    return fn


LEVEL = ["orta"]
METHODS["yayma"] = _regions_method(False, clean=False)
METHODS["yayma+temiz"] = _regions_method(False)
METHODS["yayma+temiz+zaman"] = _regions_method(True)


def evaluate(work: Path, level: str, method_names, ranges=None):
    LEVEL[0] = level
    analysis = json.loads((work / "analysis.json").read_text())
    ccip = np.load(work / "ccip.npy") if (work / "ccip.npy").exists() else None
    flagged = V.decide(analysis, level, ccip)["flagged_tracks"]
    V._absorb_fragments(analysis, flagged, work)
    n = analysis["frames_total"]
    shot_of = np.zeros(n, int)
    for k, (a, b) in enumerate(analysis["shots"]):
        shot_of[a:b + 1] = k
    idx = range(n) if not ranges else [i for a, b in ranges for i in range(a, min(b, n - 1) + 1)]
    out = {}
    for name in method_names:
        region = METHODS[name](analysis, flagged, work)
        cache = {}
        get = lambda i: cache.setdefault(i, region(i))  # noqa: E731
        opened = spilled = area = 0
        per_frame = []
        for i in idx:
            r = get(i)
            area += r.sum()
            if 0 < i < n - 1 and shot_of[i - 1] == shot_of[i] == shot_of[i + 1]:
                p, q = get(i - 1), get(i + 1)
                o = int((p & q & ~r).sum())
                s = int((r & ~p & ~q).sum())
                opened += o
                spilled += s
                per_frame.append((i, o, s))
        mean_area = area / max(len(idx), 1)
        worst = sorted(per_frame, key=lambda x: -(x[1] + x[2]))[:5]
        out[name] = {"acilma_%": round(100 * opened / max(area, 1), 2), "tasma_%": round(100 * spilled / max(area, 1), 2),
                     "ortalama_alan_%": round(100 * mean_area / (analysis["mask_size"][0] * analysis["mask_size"][1]), 1),
                     "en_kotu_kareler": worst}
    return out


def main():
    args = sys.argv[1:]
    work = Path(args[0])
    level = args[1] if len(args) > 1 and not args[1].startswith("--") else "orta"
    ranges = None
    names = list(METHODS)
    if "--kareler" in args:
        ranges = [tuple(map(int, r.split("-"))) for r in args[args.index("--kareler") + 1].split(",")]
    if "--yontem" in args:
        names = args[args.index("--yontem") + 1].split(",")
    for name, res in evaluate(work, level, names, ranges).items():
        print(f"{name:12s} açılma {res['acilma_%']:6.2f}%  taşma {res['tasma_%']:6.2f}%  "
              f"alan {res['ortalama_alan_%']:5.1f}%  en kötü {res['en_kotu_kareler']}")


if __name__ == "__main__":
    main()
