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


KAPLAMA_ADIM = 3      # her N karede bir kişi bölütleme
KENAR = 6             # 320 px genişlikte taşma bandı
KARARTILMIS = 0.4     # kişi maskesinin bu payı karartılmışsa "karartılan kişi"


def kaplama(render, kaynak, t0, sure, w=W):
    """Karartılan her kişinin AÇIK payı (kişi ∧ ¬karartma), aynı çekimde kutu eşleşmesiyle izlenip kendi medyanından
    sapma olarak. Yüz açıklığı kasıtlı ve sabit → medyana girer; hareket gecikmesiyle baş/kol taşması sıçrama yapar.
    Döner: [(t, sıçrama, ölçek)] — GPU (RTMDet-Ins) kullanır."""
    import sys as _s, os as _o
    _s.path.insert(0, _o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))))
    from kolaysansur.gercek.segment import PersonSeg
    seg = PersonSeg(); eş = esleme(render, kaynak, t0, sure)
    cap = cv2.VideoCapture(str(render)); fps = cap.get(cv2.CAP_PROP_FPS) or 24
    sc = cv2.VideoCapture(str(kaynak)); sc.set(cv2.CAP_PROP_POS_MSEC, t0 * 1000); sj = -1; sx = None
    olcum = []; onceki_g = None; cekim = 0; i = -1
    while True:
        ok, im = cap.read(); i += 1
        if not ok:
            break
        if i >= len(eş) or eş[i] is None:
            continue
        hedef = eş[i]
        if hedef < sj:
            sc.set(cv2.CAP_PROP_POS_MSEC, t0 * 1000); sj = -1
        while sj < hedef:
            ok2, sx = sc.read(); sj += 1
            if not ok2:
                sx = None; break
        h = int(im.shape[0] * w / im.shape[1]); r = cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(r, cv2.COLOR_BGR2GRAY).astype(np.float32)
        if onceki_g is not None and float(np.abs(g - onceki_g).mean()) > KESME:
            cekim += 1
        onceki_g = g
        if sx is None or i % KAPLAMA_ADIM:
            continue
        src = cv2.resize(sx, (w, h), interpolation=cv2.INTER_AREA)
        D = (r.max(2) <= SIYAH) & (src.max(2) > 3 * SIYAH)
        for inst in seg(sx):
            m = cv2.resize(inst.mask.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
            m = cv2.erode(m, np.ones((3, 3), np.uint8)).astype(bool)
            n = m.sum()
            if n < 40 or (m & D).sum() / n < KARARTILMIS:
                continue
            b = inst.box * (w / sx.shape[1])
            # Taşma karartmanın KENARINDA olur; bölütleme kişiyi yanındakiyle birleştirince uzak pikseller sayılmasın
            yakin = cv2.dilate(D.astype(np.uint8), np.ones((2 * KENAR + 1, 2 * KENAR + 1), np.uint8)).astype(bool)
            olcum.append((i / fps, cekim, b, float((m & ~D & yakin).sum() / max(1, (m & D).sum())), float((b[3] - b[1]) / h)))
    # aynı çekim + kutu örtüşmesiyle izle, iz medyanından sapma
    izler = []
    for t, c, b, a, o in olcum:
        en = None
        for z in izler:
            if z["c"] == c and _iou(z["b"], b) > 0.3 and t - z["t"] < 1.0:
                en = z; break
        if en is None:
            en = {"c": c, "v": []}; izler.append(en)
        en.update(b=b, t=t); en["v"].append((t, a, o))
    sonuc = []
    for z in izler:
        med = float(np.median([a for _, a, _ in z["v"]]))
        sonuc += [(t, max(0.0, a - med), o) for t, a, o in z["v"]]
    return sorted(sonuc)


def _iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    i = max(0, x2 - x1) * max(0, y2 - y1)
    return i / max(1e-6, (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)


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
    if "--kaplama" in arg and "--set" in arg:
        K = kaplama(f"out/gercek/karartma/klip/{no:02d}.mp4", Path.home() / "Videos/gercek/korpus" / a["film"] / a["klip"] / "klip.mkv", a["t0"], a["t1"] - a["t0"])
        for s_ in S:
            v = [x[1] for x in K if int(x[0]) == s_["sn"]]
            s_["sicrama"] = round(max(v), 3) if v else 0.0
    if "--json" in sys.argv:
        json.dump(S, open(arg[arg.index("--json") + 1], "w"))
    for s in S:
        print(s)
