"""Teslim öncesi yoğun tarama: iç çamaşırı kanıtlı çekimleri (avret.Serit.tam_yedek izlerinin çekimleri) ÇIKTI videodan
saniyede N kare tabloya döker. Denetleyici (Claude) her kareye bakar; kullanıcıya gösterilmez.

Neden (1 Ara 2026, BB v4/v5): erkek_bant_denetim "aday 0" dediği hâlde 41:24-41:35'te iki kaçak vardı; ancak çıktı bu
sahnelerde saniyede 4 kare taranınca görüldü. Bu tarama elle iki kez yapıldı → araç.

Kullanım: python tools/ic_sahne_tarama.py WORK KARAR.json CIKTI.mp4|--kaynak TABLO_ONEK [kare/sn=4]
--kaynak: render BEKLEMEDEN kaynak kare + Serit maskesi (siyah) — kural değişikliğini dakikalar içinde denetlemek için
(1 Ara: v1→v7 her render ~1 saat, kaçakların hepsi kaynak+maske ile de görünürdü). Kapsam: tam_yedek çekimleri + ±1 komşu
(BB 701 kaçağı kanıtlı çekimin komşusuydu, kapsam dışında kalmıştı).
Çıktı zamanı = kaynak − öncesindeki atlama toplamı (anlatım kartı varsa kayabilir; başlıkta kaynak zamanı yazar).
"""
import json
import os, sys
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kolaysansur.gercek import avret as A          # noqa: E402
from kolaysansur.video import _Masks, render_analizi               # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from acilan_denetim import atlamalar                # noqa: E402


def main():
    w = Path(sys.argv[1]); karar, cikti, onek = sys.argv[2:5]
    hz = float(sys.argv[5]) if len(sys.argv) > 5 else 4.0
    an, _ = render_analizi(w); f = an["fps"]   # render'ın gördüğü analiz (kimlik bölmesi dahil, 1 Ara 21:55)
    vl = json.loads((w / "vlm.json").read_text()) if (w / "vlm.json").exists() else None
    s = A.Serit(an, A.oku(w), _Masks(w), vl)
    Y = atlamalar(karar)
    cek0 = {an["tracks"][t]["shot"] for t in s.tam_yedek | s.tam}
    # Kuraldan BAĞIMSIZ kapsam da eklenir (1 Ara 21:50: BB 0:30 çekim 7 kaçağı, kural çekimi seçmediği için tarama da
    # bakmadı; aynı kör nokta). Etiket kanıtı: iz nude ortancası ≥ 0.3 ya da alt gövde etiketi ≥ 0.5 ya da VLM ic ≥ 0.5.
    kadin_ = {t for t, r in json.loads(Path(karar).read_text()).get("flagged_tracks", {}).items()} if karar.endswith(".json") else set()
    if os.environ.get("KS_TARAMA_BAGIMSIZ", "1") == "1":
        for t, tr in an["tracks"].items():
            sm = tr.get("samples") or []
            if t in kadin_:
                continue      # kadın izi zaten tüm karartmada; kapsamı şişiriyordu (nude etiketi gürültülü)
            if sm and (float(np.median([x["tags"].get("nude", 0) for x in sm])) >= 0.3 or
                       max(max(x["tags"].get(k, 0) for k in A.ALT_ETIKET) for x in sm) >= 0.5):
                cek0.add(tr["shot"])
        for sh_, r_ in (vl or {}).items():
            if isinstance(r_, dict) and (r_.get("ic", 0) >= 0.5 or r_.get("ic_gor", 0) >= A.IC_GOR_ESIK > 0):
                cek0.add(int(sh_))   # ic_gor (2 Ara): BB 729 gömlek+külot, "yalnız iç çamaşırı" 0.0 → taramada yoktu
    cek = sorted({c + d for c in cek0 for d in (-1, 0, 1) if 0 <= c + d < len(an["shots"])})
    if os.environ.get("KS_TARAMA_CEKIM"):   # yalnız bu çekimler (kapsam genişleyince yeni girenleri taramak için)
        sec_ = {int(x) for x in os.environ["KS_TARAMA_CEKIM"].split(",")}
        cek = [c for c in cek if c in sec_]
    kaynak = cikti == "--kaynak"
    anlar = []
    for sh in cek:
        a, b = an["shots"][sh][0] / f, (an["shots"][sh][1] + 1) / f
        t = a
        while t < b:
            if not any(x <= t < y for x, y in Y):
                anlar.append((sh, t))
            t += 1 / hz
    print("çekim", len(cek), "görünür kare", len(anlar))
    # Anlatım kartı çıktıya süre ekliyor → çekim başına kayma: çekimin orta kaynak karesi, çıktıda tahmin −3..+30 sn
    # penceresinde üst yarı (karartmadan az etkilenir) gri 64×36 farkıyla aranır (BB v6: 46:19'da ~birkaç sn kayma)
    kay = {}
    if kaynak:
        cap = cv2.VideoCapture(an["source"]); ims = []; son_i = -99
        for sh, t in anlar:
            i = int(round(t * f))
            for j in range(max(son_i + 1, i - 8), i):
                s.at(j)
            m = s.at(i); son_i = i
            cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, im = cap.read()
            if not ok:
                continue
            # Kaynak modunda kadın izleri de karartılır (denetimde ham kadın karesi görülmesin; 1 Ara 22:00)
            ch_ = an["frames"][i].get("chars", [])
            if any(str(c["track"]) in kadin_ for c in ch_):
                lab_ = s.masks(an["frames"][i].get("dup", i))
                if lab_ is not None:
                    km_ = np.isin(lab_, [k + 1 for k, c in enumerate(ch_) if str(c["track"]) in kadin_])
                    m = km_ if m is None else (m | km_)
            if m is not None:
                im = im.copy(); im[cv2.resize(m.astype(np.uint8), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_NEAREST) > 0] = 0
            im = cv2.resize(im, (240, 135))
            cv2.putText(im, f"{sh} {int(t // 60)}:{t % 60:04.1f}", (3, 12), 0, 0.4, (0, 255, 255), 1); ims.append(im)
        return _yaz(ims, onek)
    src = cv2.VideoCapture(an["source"]); out_ = cv2.VideoCapture(cikti)
    kucuk = lambda im: cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (64, 36))[:18].astype(float)
    son_ = 0.0
    for sh in cek:
        orta = sum(an["shots"][sh]) // 2
        src.set(cv2.CAP_PROP_POS_FRAMES, orta); ok, im = src.read()
        if not ok:
            kay[sh] = 0.0; continue
        r = kucuk(im); t = orta / f
        o0 = t - sum(min(y, t) - x for x, y in Y if x < t)
        out_.set(cv2.CAP_PROP_POS_MSEC, max(0, o0 - 3) * 1000); en = (1e9, 0.0)
        for _ in range(int(33 * f)):
            ok, im2 = out_.read()
            if not ok:
                break
            d = float(np.median(np.abs(kucuk(im2) - r)))
            if d < en[0]:
                en = (d, out_.get(cv2.CAP_PROP_POS_MSEC) / 1000 - o0)
        if en[0] > 8:
            # Eşleşme zayıf (çekim çoğunlukla karartılmış): önceki güvenilir çekimin kayması
            kay[sh] = son_
            print(f"  çekim {sh} eşleşme zayıf (fark {en[0]:.0f}) → önceki kayma {son_:+.1f} sn")
        else:
            kay[sh] = son_ = en[1]
            if abs(en[1]) > 0.5:
                print(f"  çekim {sh} kayma {en[1]:+.1f} sn (fark {en[0]:.1f})")
    cap = cv2.VideoCapture(cikti); ims = []
    for sh, t in anlar:
        o = t - sum(min(y, t) - x for x, y in Y if x < t) + kay.get(sh, 0.0)
        cap.set(cv2.CAP_PROP_POS_MSEC, o * 1000); ok, im = cap.read()
        if not ok:
            continue
        if im.mean() < 50:
            # Karanlık sahne (BB kokpit, karavan içi): bant/açıklık karede seçilmiyordu
            im = cv2.convertScaleAbs(im, alpha=1.7, beta=30)
        im = cv2.resize(im, (240, 135))
        cv2.putText(im, f"{sh} {int(t // 60)}:{t % 60:04.1f}", (3, 12), 0, 0.4, (0, 255, 255), 1); ims.append(im)
    _yaz(ims, onek)


def _yaz(ims, onek):
    for n, k in enumerate(range(0, len(ims), 64)):
        p = ims[k:k + 64]
        while len(p) % 8:
            p.append(np.zeros_like(ims[0]))
        cv2.imwrite(f"{onek}_{n:02d}.jpg", np.vstack([np.hstack(p[j:j + 8]) for j in range(0, len(p), 8)]))
    print("tablo", (len(ims) + 63) // 64, "sayfa", onek + "_NN.jpg")


if __name__ == "__main__":
    main()
