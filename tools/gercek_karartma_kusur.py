"""Karartma seti için otomatik kusur ölçümü (CPU, render edilmiş klip + kaynak + analiz).

Karartma maskesi render çıktısından okunur: çıktıda siyah (< KARA) olup kaynakta siyah olmayan (> ACIK) piksel.
Kaynak zaten karanlıksa piksel ölçüme girmez. 160x90 gri karelerde:
  titreme : çekim içinde önceki VE sonraki karede kararmış olup bu karede açık pikseller (açılma) / yalnız bu karede
            kararan pikseller (taşma); kararan alana oranı (%) ve > ESIK_KARE olan kare sayısı
  eksik   : maskesi olan karelerde işaretli kadın izinin (kafa kutusu dışı) kararan payı < EKSIK_PAY
  yuz     : işaretli kadının kafa kutusunun kararan payı > YUZ_PAY (kafa açık bırakılmalı)

  python tools/gercek_karartma_kusur.py [--no 3,5]     → out/gercek/karartma/kusur.json + özet
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import sys
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "out/gercek/karartma"
KORPUS = Path.home() / "Videos/gercek/korpus"
W, H = 160, 90
KARA, ACIK = 18, 30
ESIK_KARE = 0.015    # kare alanının bu payından fazla açılma/taşma → titreme anı
EKSIK_PAY, YUZ_PAY = 0.4, 0.5


def kareler(src: Path, t0: float | None = None, sn: float | None = None) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error"]
    if t0 is not None:
        cmd += ["-ss", f"{t0:.3f}"]
    cmd += ["-i", str(src)]
    if sn is not None:
        cmd += ["-t", f"{sn:.3f}"]
    cmd += ["-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W)


def hizala(a: np.ndarray, b: np.ndarray) -> int:
    """Kaynak (a, 0.3 sn önceden başlar) ile çıktı (b) arasında kare kayması: karartılmamış piksellerde en küçük fark."""
    best, bo = 1e9, 0
    for o in range(0, 16):
        d = []
        for k in range(5, min(len(b), 60), 5):
            j = k + o
            if 0 <= j < len(a):
                m = b[k] > KARA
                if m.sum() > 100:
                    d.append(np.abs(a[j][m].astype(int) - b[k][m]).mean())
        if d and np.mean(d) < best:
            best, bo = float(np.mean(d)), o
    return bo


def olc(a: dict) -> dict:
    w = KORPUS / a["film"] / a["klip"]
    an = json.loads((w / "analysis.json").read_text())
    fps = float(an["fps"])
    f0 = int(a["t0"] * fps)
    cik = kareler(OUT / "klip" / f"{a['no']:02d}.mp4")
    kay = kareler(w / "klip.mkv", max(f0 / fps - 0.3, 0), len(cik) / fps + 0.8)
    o = hizala(kay, cik)
    n = min(len(cik), len(kay) - o)
    cik, kay = cik[:n], kay[o:o + n]
    gecerli = kay > ACIK
    kara = (cik < KARA) & gecerli
    # çekim indeksleri (klip yerel kare)
    cekim = np.full(n, -1)
    for k, (b, e) in enumerate(an["shots"]):
        lo, hi = max(b - f0, 0), min(e - f0 + 1, n)
        if lo < hi:
            cekim[lo:hi] = k
    acil = tas = 0
    anlar = []
    alan = kara.sum()
    for i in range(1, n - 1):
        if not (cekim[i - 1] == cekim[i] == cekim[i + 1]):
            continue
        p, q, r = kara[i - 1], kara[i + 1], kara[i]
        g = gecerli[i - 1] & gecerli[i] & gecerli[i + 1]
        x = int((p & q & ~r & g).sum())
        y = int((r & ~p & ~q & g).sum())
        acil += x
        tas += y
        if max(x, y) > ESIK_KARE * W * H:
            anlar.append([i, round(i / fps, 2), x, y])
    # eksik / yüz: maskeli kareler
    # işaretli izler render'ın kullandığı güncel kodla (decision_kadin_oz.json eski kodla yazılmış olabilir)
    import contextlib, io
    import kolaysansur.video as V
    an2 = json.loads((w / "analysis.json").read_text())
    cc = np.load(w / "ccip.npy") if (w / "ccip.npy").exists() else None
    with contextlib.redirect_stderr(io.StringIO()):
        flag = V.decide(an2, "kadin", cc, w)["flagged_tracks"]
    kadin = {int(t) for t, v in flag.items() if "female" in v.get("gender", "")}
    sx, sy = W / an["width"], H / an["height"]
    eksik, yuz, bak = [], [], 0
    for i in range(n):
        f = f0 + i
        p = w / "masks" / f"{f:06d}.png"
        if not p.exists():
            continue
        m = cv2.resize(cv2.imread(str(p), cv2.IMREAD_GRAYSCALE), (W, H), interpolation=cv2.INTER_NEAREST)
        fr = an["frames"][f]
        for ci, c in enumerate(fr.get("chars", [])):     # maske etiketi = karedeki sıra + 1
            if c["track"] not in kadin:
                continue
            km = m == ci + 1
            kafa = np.zeros((H, W), bool)
            for x1, y1, x2, y2 in c["heads"]:
                kafa[int(y1 * sy):int(np.ceil(y2 * sy)), int(x1 * sx):int(np.ceil(x2 * sx))] = True
            govde = km & ~kafa & gecerli[i]
            if govde.sum() >= 40:
                bak += 1
                pay = float((kara[i] & govde).sum() / govde.sum())
                if pay < EKSIK_PAY:
                    eksik.append([i, round(i / fps, 2), c["track"], round(pay, 2)])
            # yüz: kafa kutusunun orta-alt bölgesi (saç karartılır, yüz oval açık kalır); arkadan çekimde de dolar,
            # o yüzden yalnız aday — ızgarada gözle doğrulanır
            yz = np.zeros((H, W), bool)
            for x1, y1, x2, y2 in c["heads"]:
                cx, bw, bh = (x1 + x2) / 2, x2 - x1, y2 - y1
                yz[int((y1 + 0.35 * bh) * sy):int(np.ceil((y1 + 0.8 * bh) * sy)),
                   int((cx - 0.2 * bw) * sx):int(np.ceil((cx + 0.2 * bw) * sx))] = True
            kg = yz & gecerli[i]
            if kg.sum() >= 6:
                pay = float((kara[i] & kg).sum() / kg.sum())
                if pay > YUZ_PAY:
                    yuz.append([i, round(i / fps, 2), c["track"], round(pay, 2)])
    # işaretsiz şüpheli: kesitte görünen, işaretlenmemiş, JoyTag 1girl ya da sırt skoru kadın diyen büyük iz
    supheli = []
    gor = {}
    for i in range(n):
        for c in an["frames"][f0 + i].get("chars", []):
            gor[str(c["track"])] = gor.get(str(c["track"]), 0) + 1
    for t, k in gor.items():
        if t in flag or k < fps or t not in an["tracks"]:
            continue
        ss = an["tracks"][t]["samples"]
        med = lambda key: float(np.median([x["tags"].get(key, 0) for x in ss]))  # noqa: E731
        if med("h") >= 0.25 and (med("1girl") >= 0.5 or med("sirt_skor") >= 0.005):
            supheli.append([t, k, round(med("1girl"), 2), round(med("sirt_skor"), 3), round(med("kadin_skor"), 3)])
    return {"no": a["no"], "kare": n, "supheli_iz": supheli, "kayma": o, "alan_%": round(100 * alan / max(gecerli.sum(), 1), 1),
            "acilma_%": round(100 * acil / max(alan, 1), 2), "tasma_%": round(100 * tas / max(alan, 1), 2),
            "titreme_anlari": anlar, "eksik": eksik, "yuz": yuz, "bakilan_kadin_kare": bak}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no", help="virgüllü klip numaraları")
    x = ap.parse_args()
    s = json.loads((OUT / "set.json").read_text())
    kp = OUT / "kusur.json"
    K = json.loads(kp.read_text()) if kp.exists() else {}
    secili = {int(v) for v in x.no.split(",")} if x.no else None
    for a in s:
        if not a.get("render") or (secili and a["no"] not in secili):
            continue
        r = olc(a)
        K[str(a["no"])] = r
        kp.write_text(json.dumps(K, ensure_ascii=False, indent=1))
        print(f"#{r['no']:2d} kayma {r['kayma']:+d} alan {r['alan_%']:5.1f}%  açılma {r['acilma_%']:5.2f}%  "
              f"taşma {r['tasma_%']:5.2f}%  titreme {len(r['titreme_anlari']):3d}  "
              f"eksik {len(r['eksik']):3d}/{r['bakilan_kadin_kare']}  yüz {len(r['yuz']):3d}  "
              f"şüpheli iz {r['supheli_iz']}", flush=True)


if __name__ == "__main__":
    main()
