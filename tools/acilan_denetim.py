"""Render denetimi: eski karara göre YENİ AÇILAN aralıkları bul, ÇIKTI videoda o anların karelerini tabloya dök.

Neden (1 Ara 2026, BB v2): atlama gevşeyince (ic_kadin, erkek kapısı) açılan Walt külot sahnelerinde avret bandı yoktu;
30 sn'lik ızgara örneklemesi bunu göstermedi. Açılan her aralık ayrı denetlenmeli.

Kullanım: python tools/acilan_denetim.py WORK ESKI_KARAR.json YENI_KARAR.json CIKTI.mp4 TABLO.jpg [adım_sn=1]
Çıktı zamanı = kaynak zamanı − öncesindeki atlama toplamı (yeni karara göre). Anlatım kartı eklenen render'da kayabilir:
tablo başlığında kaynak saniyesi yazar, kayma varsa göze çarpar.
"""
import json, subprocess, sys
import cv2, numpy as np


def atlamalar(p):
    d = json.load(open(p))
    iv = sorted((s["start"], s["end"]) for s in d["scenes"] if s["action"] == "skip")
    m = []
    for a, b in iv:
        if m and a <= m[-1][1]:
            m[-1][1] = max(m[-1][1], b)
        else:
            m.append([a, b])
    return m


def main():
    work, eski, yeni, cikti, tablo = sys.argv[1:6]
    adim = float(sys.argv[6]) if len(sys.argv) > 6 else 1.0
    E, Y = atlamalar(eski), atlamalar(yeni)
    ic = lambda t, L: any(a <= t < b for a, b in L)
    son = max([b for _, b in E + Y] + [0])
    anlar = [round(t * adim, 2) for t in range(int(son / adim) + 1) if ic(t * adim, E) and not ic(t * adim, Y)]
    print("açılan sn", len(anlar) * adim)
    if not anlar:
        return
    cap = cv2.VideoCapture(cikti)
    ims = []
    for t in anlar:
        o = t - sum(min(b, t) - a for a, b in Y if a < t)
        cap.set(cv2.CAP_PROP_POS_MSEC, o * 1000)
        ok, im = cap.read()
        if not ok:
            continue
        im = cv2.resize(im, (256, 144))
        cv2.putText(im, f"{int(t // 60)}:{t % 60:04.1f}", (3, 14), 0, 0.45, (0, 255, 255), 1)
        ims.append(im)
    while len(ims) % 6:
        ims.append(np.zeros_like(ims[0]))
    cv2.imwrite(tablo, np.vstack([np.hstack(ims[k:k + 6]) for k in range(0, len(ims), 6)]))
    print("tablo", tablo, len(ims), "kare")


if __name__ == "__main__":
    main()
