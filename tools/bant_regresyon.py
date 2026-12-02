"""Bant regresyon testi: düzeltilmiş kaçak karelerin maskesi (altın) yeni kuralda da kapalı mı?

Neden (1 Ara 2026, BB S01E01): kaçaklar v1→v8 tek tek düzeltildi (iz 2766/2760 bölünme, 2767 pozsuz külot, 701 ateş,
738 gömlek+külot, 699 çalı). Sonraki bir kural değişikliği bunlardan birini sessizce geri açmasın.
  python tools/bant_regresyon.py kaydet   # şimdiki maskeleri altın olarak yazar (tests/altin/*.npz)
  python tools/bant_regresyon.py          # yeni maske altının ≥ %95'ini kapatmalı; değilse çıkış 1
Altın yalnız izlenen bölgedir (kaynak video repoda yok; WORK yolu ortamdan: KS_BB_WORK).
"""
import json, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from kolaysansur.gercek import avret as A          # noqa: E402
from kolaysansur.video import _Masks, render_analizi               # noqa: E402

W = Path(os.environ.get("KS_BB_WORK", Path.home() / "Videos/gercek/breaking_bad_s01e01/is"))
# (saniye, açıklama) — kaynak zamanı
KARELER = [(2484.06, "iz 2766/2760 bölünmüş Walt"), (2487.7, "iz 2767 pozsuz külot yakın planı"),
           (2495.08, "arkadan yakın plan, şerit kayıyordu"), (3053.01, "699 çalı arkası, bant genişletme"),
           (3056.2, "701 ateşte koşan Walt"), (3175.3, "738 gömlek + külot"), (2789.2, "627 bel bandı"), (30.7, "çekim 7 kokpit sürücü, zincirleme komşu"), (3262.3, "749 gömlek önü açık + külot"), (3294.1, "751 kimlik bölmesi 3468→3517"), (3002.5, "688 arkadan külot, kafa tutma kutusu düşüyordu"), (2487.9, "521 külot yakın planı, kafa tutma"),
           (120.8, "34 eğik gövde, diz yok: dikey uyluk (UYLUK_DIKEY)"), (2237.4, "466 kabinde boxer (IC_GOR)"), (3121.0, "729 gömlek+külot, kalça kadraj dışı (OMUZ_GOVDE)"),
           (3065.23, "703 alevde tespit kayboluyor, bant taşıma (SERIT_KAYIP)")]
ESIK = 0.95


def maskeler():
    an, _ = render_analizi(W); f = an["fps"]   # render'ın gördüğü analiz (kimlik bölmesi dahil)
    vl = A.vlm_oku(W)
    s = A.Serit(an, A.oku(W), _Masks(W), vl); out = {}
    for t, _ in KARELER:
        i = int(round(t * f))
        for j in range(i - A.SERIT_KAYIP, i):   # taşıma durumu önceki karelerden
            s.at(j)
        m = s.at(i)
        out[t] = np.zeros(s.shape, bool) if m is None else m
    return out


def main():
    p = ROOT / "tests/altin/bb_s01e01_bant.npz"
    M = maskeler()
    if sys.argv[1:] == ["kaydet"]:
        np.savez_compressed(p, **{str(t): np.packbits(m) for t, m in M.items()}, shape=np.array(next(iter(M.values())).shape))
        print("kaydedildi", p, len(M)); return
    z = np.load(p); sh = tuple(z["shape"]); kotu = 0
    for t, ad in KARELER:
        if str(t) not in z.files:
            print(f"YENİ        {t:8.2f} {ad:<40} altın yok (kaydet ile eklenir)"); continue
        g = np.unpackbits(z[str(t)])[: sh[0] * sh[1]].reshape(sh).astype(bool)
        pay = (M[t] & g).sum() / max(1, g.sum())
        ok = pay >= ESIK; kotu += not ok
        print(f"{'OK ' if ok else 'GERİ AÇILDI'} {t:8.2f} {ad:<40} altın örtümü {pay:.2f}")
    sys.exit(1 if kotu else 0)


if __name__ == "__main__":
    main()
