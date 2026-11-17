"""Çıktı videosundaki bir an neden öyle sansürlendi: çıktı zamanı → kaynak kare, o karedeki karakterlerin
işaret durumu, sebepleri ve etiketleri; yanında kaynak | çıktı | numaralı maske görseli.
Kullanım: python tools/neden.py <iş dizini> <çıktı video> <görsel dizini> mm:ss [mm:ss ...]
"""
import json, sys
from bisect import bisect_right
from pathlib import Path

import cv2
import numpy as np

work, out_video, img_dir = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
img_dir.mkdir(parents=True, exist_ok=True)
a = json.loads((work / "analysis.json").read_text())
d = json.loads((work / "decision_orta.json").read_text())
# Karar iz bölmeyle yeni iz numaraları üretir (video._split_identity_switch): aynısını burada da uygula
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kolaysansur.video import _split_identity_switch  # noqa: E402
_split_identity_switch(a, np.load(work / "ccip.npy") if (work / "ccip.npy").exists() else None)
fps, frames, tracks = a["fps"], a["frames"], a["tracks"]
flag = d["flagged_tracks"]
shot_starts = [s for s, _ in a["shots"]]

# atlanan aralıklar (birleştirilmiş, kare cinsinden — render ile aynı yuvarlama)
skip = np.zeros(a["frames_total"], bool)
for s in d["scenes"]:
    if s["action"] == "skip":
        skip[max(0, int(s["start"] * fps)):min(len(skip), int(np.ceil(s["end"] * fps)))] = True
kept = np.flatnonzero(~skip)          # çıktı karesi i → kaynak karesi kept[i]

WATCH = ("breasts", "large_breasts", "cleavage", "thighs", "bare_legs", "legs", "miniskirt", "skirt", "short_shorts",
         "navel", "midriff", "ass", "ass_focus", "bodysuit", "leotard", "skin_tight", "swimsuit", "bikini", "underwear",
         "upper_body", "cowboy_shot", "full_body", "lower_body", "1girl", "1boy", "male_focus", "pants", "long_skirt",
         "jacket", "shirt", "school_uniform", "dress", "pantyhose", "thighhighs", "covered_navel", "crop_top")


def sample_near(tid, f):
    ss = tracks[str(tid)]["samples"]
    return min(ss, key=lambda s: abs(s["frame"] - f)) if ss else None


def scene_at(t):
    return [(s["start"], s["end"], s["action"], s.get("reasons", s.get("reason", ""))) for s in d["scenes"]
            if s["start"] <= t <= s["end"] and s["action"] != "keep"]


cap_src, cap_out = cv2.VideoCapture(a["source"]), cv2.VideoCapture(out_video)
for arg in sys.argv[4:]:
    m, s = arg.split(":")
    t_out = int(m) * 60 + float(s)
    i_out = int(round(t_out * fps))
    f = int(kept[min(i_out, len(kept) - 1)])
    fu = frames[f].get("dup", f)
    print(f"\n=== çıktı {arg} → kaynak kare {f} ({f / fps:.1f} sn), sahne {bisect_right(shot_starts, f) - 1}"
          f"{' (kopya→' + str(fu) + ')' if fu != f else ''}")
    for sc in scene_at(f / fps):
        print("   sahne kararı:", sc)
    chars = frames[fu].get("chars", [])
    for k, c in enumerate(chars):
        tid = str(c["track"])
        fl = flag.get(tid)
        smp = sample_near(tid, fu)
        tags = {} if smp is None else smp["tags"]
        watch = {k_: round(v, 2) for k_, v in sorted(tags.items(), key=lambda x: -x[1]) if k_ in WATCH and v >= 0.25}
        tr = tracks[tid]
        print(f"  [{k + 1}] iz {tid}{' (zayıf)' if c.get('weak') else ''} {'İŞARETLİ ' + str(fl['reasons'][:4]) if fl else 'işaretsiz'}"
              f"  kafa {len(c['heads'])}  boy {smp['h'] if smp else '?'}  örnek kare {smp['frame'] if smp else '-'}"
              f"  iz {tr['first']}-{tr['last']}")
        print(f"      {watch}")
    # görsel: kaynak | çıktı | numaralı maske
    cap_src.set(cv2.CAP_PROP_POS_FRAMES, f); _, src = cap_src.read()
    cap_out.set(cv2.CAP_PROP_POS_FRAMES, i_out); _, out = cap_out.read()
    h, w = src.shape[:2]
    vis = src.copy()
    mp = work / "masks" / f"{fu:06d}.png"
    if mp.exists():
        lab = cv2.resize(cv2.imread(str(mp), 0), (w, h), interpolation=cv2.INTER_NEAREST)
        for k, c in enumerate(chars):
            m_ = lab == k + 1
            if not m_.any():
                continue
            col = (0, 0, 255) if str(c["track"]) in flag else (0, 200, 0)
            vis[m_] = (0.55 * vis[m_] + 0.45 * np.array(col)).astype(np.uint8)
            ys, xs = np.nonzero(m_)
            cv2.putText(vis, str(k + 1), (int(xs.mean()), int(ys.mean())), cv2.FONT_HERSHEY_SIMPLEX, 3, (255, 255, 255), 8)
            cv2.putText(vis, str(k + 1), (int(xs.mean()), int(ys.mean())), cv2.FONT_HERSHEY_SIMPLEX, 3, col, 4)
            for hb in c["heads"]:
                x1, y1, x2, y2 = map(int, hb)
                cv2.rectangle(vis, (x1, y1), (x2, y2), (255, 255, 0), 4)
    row = np.hstack([cv2.resize(x, (640, 360)) for x in (src, out if out is not None else src, vis)])
    cv2.imwrite(str(img_dir / f"{arg.replace(':', '_')}.jpg"), row)
