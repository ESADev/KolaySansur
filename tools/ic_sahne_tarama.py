"""Teslim öncesi yoğun tarama: iç çamaşırı kanıtlı çekimleri (avret.Serit.tam_yedek izlerinin çekimleri) ÇIKTI videodan
saniyede N kare tabloya döker. Denetleyici (Claude) her kareye bakar; kullanıcıya gösterilmez.

Neden (1 Ara 2026, BB v4/v5): erkek_bant_denetim "aday 0" dediği hâlde 41:24-41:35'te iki kaçak vardı; ancak çıktı bu
sahnelerde saniyede 4 kare taranınca görüldü. Bu tarama elle iki kez yapıldı → araç.

Kullanım: python tools/ic_sahne_tarama.py WORK KARAR.json CIKTI.mp4 TABLO_ONEK [kare/sn=4]
Çıktı zamanı = kaynak − öncesindeki atlama toplamı (anlatım kartı varsa kayabilir; başlıkta kaynak zamanı yazar).
"""
import json, sys
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kolaysansur.gercek import avret as A          # noqa: E402
from kolaysansur.video import _Masks               # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from acilan_denetim import atlamalar                # noqa: E402


def main():
    w = Path(sys.argv[1]); karar, cikti, onek = sys.argv[2:5]
    hz = float(sys.argv[5]) if len(sys.argv) > 5 else 4.0
    an = json.loads((w / "analysis.json").read_text()); f = an["fps"]
    vl = json.loads((w / "vlm.json").read_text()) if (w / "vlm.json").exists() else None
    s = A.Serit(an, A.oku(w), _Masks(w), vl)
    Y = atlamalar(karar)
    cek = sorted({an["tracks"][t]["shot"] for t in s.tam_yedek | s.tam})
    anlar = []
    for sh in cek:
        a, b = an["shots"][sh][0] / f, (an["shots"][sh][1] + 1) / f
        t = a
        while t < b:
            if not any(x <= t < y for x, y in Y):
                anlar.append((sh, t))
            t += 1 / hz
    print("çekim", len(cek), "görünür kare", len(anlar))
    cap = cv2.VideoCapture(cikti); ims = []
    for sh, t in anlar:
        o = t - sum(min(y, t) - x for x, y in Y if x < t)
        cap.set(cv2.CAP_PROP_POS_MSEC, o * 1000); ok, im = cap.read()
        if not ok:
            continue
        im = cv2.resize(im, (240, 135))
        cv2.putText(im, f"{sh} {int(t // 60)}:{t % 60:04.1f}", (3, 12), 0, 0.4, (0, 255, 255), 1); ims.append(im)
    for n, k in enumerate(range(0, len(ims), 64)):
        p = ims[k:k + 64]
        while len(p) % 8:
            p.append(np.zeros_like(ims[0]))
        cv2.imwrite(f"{onek}_{n:02d}.jpg", np.vstack([np.hstack(p[j:j + 8]) for j in range(0, len(p), 8)]))
    print("tablo", (len(ims) + 63) // 64, "sayfa", onek + "_NN.jpg")


if __name__ == "__main__":
    main()
