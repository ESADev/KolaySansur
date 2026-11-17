"""Tam bölüm fp16 doğrulaması: verilen fp16 ayarıyla analiz + orta render, sonra eski render'la kare kare
karşılaştırma. Atlanan sahneler değiştiyse kareler hizalanmaz; önce karar farkı raporlanır.
Kullanım: python tools/fp16_full.py <eski iş dizini> <eski render> <yeni iş dizini> <yeni render> <KS_FP16> <çıktı dizini>"""
import json, os, subprocess, sys, time
from pathlib import Path
import numpy as np, cv2

old_w, old_out, new_w, new_out, fp, rep = sys.argv[1:7]
rep = Path(rep); rep.mkdir(parents=True, exist_ok=True)
src = json.load(open(Path(old_w) / "analysis.json"))["source"]
env = dict(os.environ, KS_FP16=fp)
if not Path(new_out).exists():
    t = time.time()
    subprocess.run([sys.executable, "-m", "kolaysansur", "analyze", src, "-w", new_w], env=env, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"analiz {time.time() - t:.0f} sn", flush=True)
    subprocess.run([sys.executable, "-m", "kolaysansur", "render", new_w, "-l", "orta", "-o", new_out], env=env, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def skips(w):
    d = json.load(open(Path(w) / "decision_orta.json"))
    return [(round(s["start"], 2), round(s["end"], 2)) for s in d["scenes"] if s["action"] == "skip"]
so, sn = skips(old_w), skips(new_w)
print("atlanan eski:", so); print("atlanan yeni:", sn)
if so != sn:
    print("UYARI: atlanan sahneler farklı, kare karşılaştırması hizasız olur; durdu"); sys.exit(1)

a = json.load(open(Path(old_w) / "analysis.json")); fps = a["fps"]
keep = np.ones(a["frames_total"], bool)
for s, e in so:
    keep[int(s * fps):int(np.ceil(e * fps))] = False
cs, ca, cb = cv2.VideoCapture(src), cv2.VideoCapture(old_out), cv2.VideoCapture(new_out)
rows, tot_a, tot_open, tot_close = [], 0, 0, 0
for i in range(a["frames_total"]):
    ok, s = cs.read()
    if not ok: break
    if not keep[i]: continue
    oa, fa = ca.read(); ob, fb = cb.read()
    if not (oa and ob): break
    dark = s.max(2) < 30
    ka = (fa.max(2) < 12) & ~dark; kb = (fb.max(2) < 12) & ~dark
    A, o, c = int(ka.sum()), int((ka & ~kb).sum()), int((kb & ~ka).sum())
    tot_a += A; tot_open += o; tot_close += c
    rows.append((i, A, o, c))
r = np.array(rows)
print(f"{len(r)} kare | açılma %{100 * tot_open / max(tot_a, 1):.3f} | fazladan karartma %{100 * tot_close / max(tot_a, 1):.3f}")
frac = r[:, 2] / np.maximum(r[:, 1], 1)
big = (r[:, 2] > 0.005 * 1920 * 1080)
print("açılması kareyi %0.5'ten fazla etkileyen kare:", int(big.sum()), "| açılma oranı >%10 ve >2000 px:",
      int(((frac > 0.1) & (r[:, 2] > 2000)).sum()))
order = np.argsort(-r[:, 2])[:12]
print("en çok açılan kareler (kaynak kare, sn, açılan px, oran):")
for k in order:
    i, A, o, c = r[k]
    print(f"  {i} {i / fps:7.1f}s {o:7d} px %{100 * o / max(A, 1):.1f}")
np.save(rep / "satirlar.npy", r)
