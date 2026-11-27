"""Tam analiz yerine yalnız olay aralıkları: referanstaki olayları ±PAY sn kliplere keser, her klibe tara.npz dilimini
(kare indeksi kaydırılmış) koyar. Analizden sonra --olc ile kararı bölüm zamanına kaydırıp ölçer.
  python tools/gercek_klip.py hazirla WORK GT.json --src VIDEO   → WORK/klip_<a>/klip.mkv + tara.npz + kuyruk.txt
  python tools/gercek_klip.py olc WORK GT.json [seviye]           → kliplerin karar birleşimi, olc (yalnız klip içi)
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

PAY = 60.0


def pencereler(gt):
    iv = sorted([max(0.0, e["t"][0] - PAY), e["t"][1] + PAY] for e in gt["olaylar"])
    m = []
    for a, b in iv:
        if m and a <= m[-1][1]:
            m[-1][1] = max(m[-1][1], b)
        else:
            m.append([a, b])
    return m


def hazirla(w: Path, gt, src):
    z = dict(np.load(w / "tara.npz"))
    fps = float(z["fps"])
    satir = []
    for a, b in pencereler(gt):
        k = w / f"klip_{int(a)}"
        k.mkdir(exist_ok=True)
        v = k / "klip.mkv"
        if not v.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", src, "-t", f"{b - a:.3f}",
                            "-map", "0:v:0", "-an", "-sn", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
                            str(v)], check=True)
        f0 = int(round(a * fps))
        sel = (z["frame"] >= f0) & (z["frame"] < int(round(b * fps)))
        np.savez(k / "tara.npz", **{n: (x[sel] if hasattr(x, "shape") and x.shape[:1] == z["frame"].shape else x)
                                     for n, x in z.items()} | {"frame": z["frame"][sel] - f0})
        (k / "offset.json").write_text(json.dumps({"a": a, "b": b}))
        satir.append(str(k))
    (w / "kuyruk.txt").write_text("\n".join(satir) + "\n")
    print("\n".join(satir))


def olc_(w: Path, gt, lv):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from gercek_atlama_olc import olc
    from kolaysansur.video import decide
    sk, pen = [], []
    for k in sorted(w.glob("klip_*")):
        if not (k / "analysis.json").exists():
            print("analiz yok:", k.name); continue
        o = json.loads((k / "offset.json").read_text())
        c = k / "ccip.npy"
        d = decide(json.loads((k / "analysis.json").read_text()), lv, np.load(c) if c.exists() else None, k)
        (k / f"decision_{lv}.json").write_text(json.dumps(d, ensure_ascii=False))
        sk += [(x["start"] + o["a"], x["end"] + o["a"]) for x in d["scenes"] if x["action"] == "skip"]
        pen.append((o["a"], o["b"]))
    # yalnız klip pencereleri içinde ölç: GT'yi pencerelere kırp
    g = dict(gt)
    g["olaylar"] = [e for e in gt["olaylar"] if any(a <= e["t"][0] and e["t"][1] <= b for a, b in pen)]
    print(f"{len(pen)} klip, {sum(b - a for a, b in pen):.0f} sn")
    olc(sk, g)


if __name__ == "__main__":
    cmd, w, gt = sys.argv[1], Path(sys.argv[2]), json.load(open(sys.argv[3]))
    if cmd == "hazirla":
        hazirla(w, gt, sys.argv[sys.argv.index("--src") + 1])
    else:
        olc_(w, gt, sys.argv[4] if len(sys.argv) > 4 else "kadin")
