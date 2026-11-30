"""Karartma güven puanı, ilk sürüm (kullanıcı 30 Kas 22:55: "gözle bakmadan karartmanın ne kadar iyi olduğunu ölçebilir
miyiz, tutarlılık, ön plan/arka plan"). Yalnız render çıktısından, CPU'da:
  karartma maskesi D_t = saf siyah (≤ SIYAH) bağlı bölgeler (letterbox ve ilk/son siyah kareler hariç),
  - tutarsizlik: aynı çekim içinde ardışık maskeler arası 1-IoU (titreme, sıçrama, açılıp kapanma)
  - kenar_hareket: maske sınırının ÇEVRESİNDE (dışında) görüntü değişimi / maske değişimi — içerik hareket edip maske
    yerinde kalınca (geride kalma, #15 16 sn) büyür
  - olcek: en büyük maske bileşeninin yüksekliği / kare yüksekliği (ön plan ~ büyük, arka plan ~ küçük)
Saniye başına özet → stdout / json. Kullanım: python tools/karartma_guven.py klip.mp4 [--json çıktı]"""
import json, sys
import cv2, numpy as np

SIYAH, W, KESME = 4, 320, 40.0


def esleme(render, kaynak, t0, sure, kw=160):
    """Her render karesi → özgün klipte kare sırası. Küçük karelerle, render karesinin siyah olmayan pikselleri üzerinde
    en yakın kaynak karesi; önce önceki eşleşmenin hemen ilerisine bakılır, tutmazsa tüm aralıkta aranır (atlama)."""
    src = cv2.VideoCapture(str(kaynak)); src.set(cv2.CAP_PROP_POS_MSEC, t0 * 1000)
    S = []
    while len(S) < int((sure + 2) * (src.get(cv2.CAP_PROP_FPS) or 24)):
        ok, x = src.read()
        if not ok:
            break
        S.append(cv2.resize(x, (kw, int(x.shape[0] * kw / x.shape[1])), interpolation=cv2.INTER_AREA).astype(np.int16))
    cap = cv2.VideoCapture(str(render)); eş = []; j0 = 0
    while True:
        ok, im = cap.read()
        if not ok:
            break
        r = cv2.resize(im, (kw, int(im.shape[0] * kw / im.shape[1])), interpolation=cv2.INTER_AREA).astype(np.int16)
        gor = r.max(2) > SIYAH
        def f(j):
            return float(np.abs(S[j] - r)[gor].mean()) if gor.any() and S[j].shape == r.shape else 1e9
        yakin = range(j0, min(len(S), j0 + 4))
        j = min(yakin, key=f, default=None)
        if j is None or f(j) > 6:
            j = min(range(len(S)), key=f) if S else None
        eş.append(j)
        if j is not None:
            j0 = j + 1
    return eş


def olc(yol, w=W, kaynak=None, t0=0.0, sure=0.0):
    cap = cv2.VideoCapture(str(yol)); fps = cap.get(cv2.CAP_PROP_FPS) or 24
    eş = esleme(yol, kaynak, t0, sure) if kaynak else None
    if eş is not None:
        sc = cv2.VideoCapture(str(kaynak)); sc.set(cv2.CAP_PROP_POS_MSEC, t0 * 1000); sj = -1; sx = None
    onceki = onceki_g = None; satir = []
    while True:
        ok, im = cap.read()
        if not ok:
            break
        h = int(im.shape[0] * w / im.shape[1]); im = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32)
        d = (im.max(2) <= SIYAH).astype(np.uint8)
        if eş is not None and len(satir) < len(eş) and eş[len(satir)] is not None:
            hedef = eş[len(satir)]
            if hedef < sj:
                sc.set(cv2.CAP_PROP_POS_MSEC, t0 * 1000); sj = -1
            while sj < hedef:
                ok2, sx = sc.read(); sj += 1
                if not ok2:
                    sx = None; break
            src = None if sx is None else cv2.resize(sx, (w, h), interpolation=cv2.INTER_AREA)
            if src is not None and src.shape == im.shape:
                d &= (src.max(2) > 3 * SIYAH).astype(np.uint8)      # özgünde de karanlıksa karartma değil
        d = cv2.morphologyEx(d, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        satir_bos = d.mean(1) > 0.98; d[satir_bos] = 0           # letterbox satırları
        n, lab, st, _ = cv2.connectedComponentsWithStats(d)
        buyuk = [i for i in range(1, n) if st[i, 4] >= 0.002 * w * h]
        D = np.isin(lab, buyuk) if buyuk else np.zeros_like(d, bool)
        alan = D.mean() / max(1e-6, 1 - satir_bos.mean())
        olcek = max((st[i, 3] / h for i in buyuk), default=0.0)
        kes = onceki_g is not None and float(np.abs(g - onceki_g).mean()) > KESME
        tut = kh = 0.0
        if onceki is not None and not kes and (D.any() or onceki.any()):
            u = (D | onceki).sum(); tut = 1 - (D & onceki).sum() / max(1, u)
            kenar = cv2.dilate(onceki.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool) & ~onceki & ~D
            if kenar.sum() > 30:
                ic_deg = float(np.abs(g - onceki_g)[kenar].mean())
                mask_deg = (D ^ onceki).sum() / max(1, onceki.sum()) * 100
                kh = ic_deg / (1.0 + mask_deg)
        satir.append((len(satir) / fps, alan, olcek, tut, kh, kes))
        onceki, onceki_g = D, g
    return fps, satir


def saniyeler(fps, satir):
    sn = {}
    for t, alan, olcek, tut, kh, kes in satir:
        s = sn.setdefault(int(t), {"alan": [], "olcek": [], "tut": [], "kh": []})
        s["alan"].append(alan); s["olcek"].append(olcek); s["tut"].append(tut); s["kh"].append(kh)
    return [{"sn": k, "alan": round(float(np.mean(v["alan"])), 3), "olcek": round(float(np.max(v["olcek"])), 2),
             "tutarsizlik": round(float(np.percentile(v["tut"], 90)), 3), "kenar_hareket": round(float(np.percentile(v["kh"], 90)), 2)}
            for k, v in sorted(sn.items())]


if __name__ == "__main__":
    arg = sys.argv
    if "--set" in arg:      # --set NO: set.json'dan kaynak klip ve t0
        from pathlib import Path
        no = int(arg[arg.index("--set") + 1]); a = [x for x in json.load(open("out/gercek/karartma/set.json")) if x["no"] == no][0]
        fps, satir = olc(f"out/gercek/karartma/klip/{no:02d}.mp4", kaynak=Path.home() / "Videos/gercek/korpus" / a["film"] / a["klip"] / "klip.mkv", t0=a["t0"], sure=a["t1"] - a["t0"])
    else:
        fps, satir = olc(arg[1])
    S = saniyeler(fps, satir)
    if "--json" in sys.argv:
        json.dump(S, open(arg[arg.index("--json") + 1], "w"))
    for s in S:
        print(s)
