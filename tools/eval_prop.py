"""Maske yayma (Cutie / SAM2) + dedektör birleştirme denemesi (DEVA tarzı), eval_flicker ile ölçülür.

Her işaretli karakter grubu (iz + parçaları) için, sahne içinde:
  1. Çapa kareleri: alanı grup medyanının 0.5-1.5 katı ve komşu karelerle en tutarlı (IoU) maske.
     Uzun sahnede her ~CHUNK benzersiz karede bir çapa.
  2. Her çapadan iki yönlü yayma; her kare en yakın çapanın sonucunu alır.
  3. Birleştirme: dedektör maskesi D, yayılan P.
       D var, IoU(D,P) >= 0.5 → mevcut ∪ P  (bölünen/eksik parçayı P doldurur)
       D var, uyuşmuyor        → mevcut      (P başka karaktere kaymış olabilir)
       D yok                   → mevcut ∪ P (güven >= PROP_CONF ise)  (dedektör kaybetti)
     'mevcut' = şu anki render'ın yumuşatılmış dedektör bölgesi.
Yayma sonuçları önbelleğe yazılır (aynı yöntem tekrar ölçülürken yeniden hesaplanmaz).

    python tools/eval_prop.py <analiz klasörü> <video> [seviye] [--yontem cutie,sam2]
"""
from __future__ import annotations

import json
import pickle
import sys
import time
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kolaysansur import video as V  # noqa: E402
import eval_flicker as E  # noqa: E402

CHUNK = 60
MATCH_IOU = 0.5
PROP_CONF = {"cutie": 0.8, "sam2": 0.5}
GUARD = True
AREA_MAX = 1.3
HEAD_PAD = 0.3
CLIP = True
CLIP_PX = 30


def _iou(a, b):
    u = (a | b).sum()
    return (a & b).sum() / u if u else 0.0


def groups_per_shot(analysis, flagged, work):
    """(sahne, grup) → {benzersiz kare: dedektör maskesi (960x540 bool)}"""
    frames = analysis["frames"]
    masks = V._Masks(work)
    group = {t: (v["reasons"][0].split(":")[1] if v.get("fragment") else t) for t, v in flagged.items()}
    starts = [s[0] for s in analysis["shots"]]
    out = defaultdict(dict)
    for i, f in enumerate(frames):
        if "dup" in f:
            continue
        labs = defaultdict(list)
        for k, c in enumerate(f.get("chars", [])):
            t = str(c["track"])
            if t in flagged:
                labs[group[t]].append(k + 1)
        for g, ls in labs.items():
            shot = int(np.searchsorted(starts, i, side="right") - 1)
            out[(shot, g)][i] = np.isin(masks(i), ls)
    return out


def anchors(det: dict) -> list[int]:
    ks = sorted(det)
    area = np.array([det[k].sum() for k in ks], float)
    med = np.median(area)
    score = []
    for n, k in enumerate(ks):
        if not (0.5 * med <= area[n] <= 1.5 * med):
            score.append(-1)
            continue
        nb = [det[ks[j]] for j in (n - 1, n + 1) if 0 <= j < len(ks)]
        score.append(np.mean([_iou(det[k], m) for m in nb]) if nb else 0)
    picks = []
    for c in range(0, len(ks), CHUNK):
        seg = list(range(c, min(c + CHUNK, len(ks))))
        best = max(seg, key=lambda n: score[n])
        if score[best] >= 0:
            picks.append(ks[best])
    return picks or [ks[int(np.argmax(area))]]


def load_frames(video, idxs):
    want, out = set(idxs), {}
    cap = cv2.VideoCapture(str(video))
    for i in range(max(want) + 1):
        ok, img = cap.read()
        if not ok:
            break
        if i in want:
            out[i] = img
    return out


def propagate_all(name, analysis, flagged, work, video):
    cache = work / f"prop_{name}.pkl"
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    if name == "cutie":
        from kolaysansur.prop_cutie import CutiePropagator
        P = CutiePropagator()
    else:
        from kolaysansur.prop_sam2 import Sam2Propagator
        P = Sam2Propagator()
    frames = analysis["frames"]
    shots = analysis["shots"]
    gps = groups_per_shot(analysis, flagged, work)
    mw, mh = analysis["mask_size"]
    res = {}
    t0, nframes = time.time(), 0
    for (shot, g), det in gps.items():
        a, b = shots[shot]
        uniq = [i for i in range(a, b + 1) if "dup" not in frames[i]]
        lo, hi = uniq.index(min(det)), uniq.index(max(det))
        span = uniq[max(0, lo - 8):hi + 9]
        imgs = load_frames(video, span)
        span = [i for i in span if i in imgs]
        best = {}
        for anc in anchors(det):
            out = P.propagate([imgs[i] for i in span], span.index(anc), det[anc])
            nframes += len(span)
            for i, (m, conf) in zip(span, out):
                d = abs(i - anc)
                if i not in best or d < best[i][0]:
                    sm = cv2.resize(m.astype(np.uint8), (mw, mh), interpolation=cv2.INTER_NEAREST).astype(bool)
                    best[i] = (d, sm, float(conf))
        res[(shot, g)] = {i: (m, c) for i, (_, m, c) in best.items()}
    print(f"  {name}: {nframes} kare yayıldı, {time.time() - t0:.0f} sn", file=sys.stderr)
    cache.write_bytes(pickle.dumps(res))
    return res


def make_method(name, video):
    def method(analysis, flagged, work):
        prop = propagate_all(name, analysis, flagged, work, video)
        gps = groups_per_shot(analysis, flagged, work)
        base = E.METHODS["mevcut"](analysis, flagged, work)
        frames = analysis["frames"]
        mw, mh = analysis["mask_size"]
        sx, sy = mw / analysis["width"], mh / analysis["height"]
        group = {t: (v["reasons"][0].split(":")[1] if v.get("fragment") else t) for t, v in flagged.items()}
        heads_of = defaultdict(list)  # (kare, grup) → kafa kutuları (küçük maske ölçeğinde)
        for i, f in enumerate(frames):
            for c in f.get("chars", []):
                if str(c["track"]) in flagged:
                    heads_of[(i, group[str(c["track"])])] += [(x1 * sx, y1 * sy, x2 * sx, y2 * sy) for x1, y1, x2, y2 in c["heads"]]
        fused = defaultdict(lambda: np.zeros((mh, mw), bool))
        for key, pm in prop.items():
            det = gps[key]
            dk = sorted(det)
            for i, (p, conf) in pm.items():
                if CLIP:
                    # Taşma koruması: yayılan maske, en yakın tespitli karelerin maskelerinin CLIP_PX
                    # genişletilmişinin dışına çıkamaz (arka plana / altyazıya sızma)
                    near = sorted(dk, key=lambda k: abs(k - i))[:2]
                    zone = cv2.dilate(np.any([det[k] for k in near], 0).astype(np.uint8),
                                      cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * CLIP_PX + 1,) * 2)).astype(bool)
                    p = p & zone
                if GUARD and not (det.get(i) is not None and det[i].any()):
                    # Dedektör yok: yalnız yayılan maske. Koruma: (a) en yakın tespitli karelerin alanının
                    # AREA_MAX katını aşamaz (tüm kareyi kaplama), (b) en yakın tespitli karelerin kafaları
                    # genişletilip düşülür (yüz yakın planında yüzü karartma).
                    near = sorted(dk, key=lambda k: abs(k - i))[:2]
                    if p.sum() > AREA_MAX * max(det[k].sum() for k in near):
                        continue
                    p = p.copy()
                    for k in near:
                        for x1, y1, x2, y2 in heads_of[(k, key[1])]:
                            pw, ph = (x2 - x1) * HEAD_PAD, (y2 - y1) * HEAD_PAD
                            E._cut_heads(p, [(x1 - pw, y1 - ph, x2 + pw, y2 + ph)])
                d = det.get(i)
                # Dedektör tarafı zaten 'mevcut' (yumuşatılmış) bölgede; burada yalnız P eklenir.
                # Ham D eklenmez: ani büyüme (KNY 7362 kuşak) geri gelmesin.
                if d is not None and d.any():
                    if _iou(d, p) >= MATCH_IOU:
                        fused[i] |= p
                elif conf >= PROP_CONF[name]:
                    fused[i] |= p

        def region(i):
            src = frames[i]["dup"] if "dup" in frames[i] else i
            r = base(i)
            if src in fused:
                r = r | E._cut_heads(fused[src].copy(), E._heads_small(analysis, i, sx, sy))
            return r
        return region
    method.__name__ = name
    return method


def main():
    args = sys.argv[1:]
    work, video = Path(args[0]), Path(args[1])
    level = args[2] if len(args) > 2 and not args[2].startswith("--") else "orta"
    names = args[args.index("--yontem") + 1].split(",") if "--yontem" in args else ["cutie", "sam2"]
    for n in names:
        E.METHODS[n] = make_method(n, video)
    for name, res in E.evaluate(work, level, ["mevcut"] + names).items():
        print(f"{name:12s} açılma {res['acilma_%']:6.2f}%  taşma {res['tasma_%']:6.2f}%  "
              f"alan {res['ortalama_alan_%']:5.1f}%  en kötü {res['en_kotu_kareler']}")


if __name__ == "__main__":
    main()
