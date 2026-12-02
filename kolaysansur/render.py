"""Sansürü kareye uygular."""
from __future__ import annotations

import cv2
import numpy as np
from functools import lru_cache


@lru_cache(maxsize=256)
def _elips_parcalari(r: int) -> tuple:
    E = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)).astype(bool)
    a = E.sum(1) // 2                      # satır yarı genişliği (dy = -r..r), simetrik
    return tuple(cv2.getStructuringElement(cv2.MORPH_RECT, (2 * ak + 1, 2 * int(np.abs(np.nonzero(a >= ak)[0] - r).max()) + 1))
                 for ak in sorted(set(a.tolist())))


def elips_dilate(m: np.ndarray, r: int) -> np.ndarray:
    """cv2.dilate(m, MORPH_ELLIPSE (2r+1)²) ile BİREBİR (uint8). Elips çekirdek = farklı yarı genişlikli dikdörtgenlerin
    birleşimi; dikdörtgen dilate ayrıştırılabilir. r 25-60'ta 2.5-3x hızlı (2 Ara: render döngüsünde baş payı dilate'i
    %10). Ayrıca yalnız dolu pikselleri saran kutu (+r) işlenir: tam kare boyu maskede küçük şekil için büyük kazanç."""
    ys, xs = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
    out = np.zeros_like(m)
    if not len(ys):
        return out
    y1, y2 = max(ys[0] - r, 0), min(ys[-1] + r + 1, m.shape[0])
    x1, x2 = max(xs[0] - r, 0), min(xs[-1] + r + 1, m.shape[1])
    c = m[y1:y2, x1:x2]
    o = out[y1:y2, x1:x2]
    for k in _elips_parcalari(r):
        np.maximum(o, cv2.dilate(c, k), out=o)
    return out


def body_mask(mask: np.ndarray, heads: list[list[float]], grow: float = 0.012) -> np.ndarray:
    """Karakter maskesi (biraz genişletilmiş) eksi kafa kutuları → karartılacak alan."""
    h, w = mask.shape
    k = max(3, int(max(h, w) * grow) | 1)
    out = cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    for x1, y1, x2, y2 in heads:
        out[int(max(y1, 0)):int(min(y2, h)), int(max(x1, 0)):int(min(x2, w))] = 0
    return out.astype(bool)


SOFT_SCALE = 4        # siluet bozma küçültülmüş maskede yapılır (hız)
SOFT_CLOSE = 0.10     # kapama çekirdeği / parça yüksekliği: bel-kalça kıvrımı, bacak arası gibi girintiler dolar
SOFT_SIGMA = 0.045    # bulanıklık / parça yüksekliği: göğüs/kalça çıkıntısı düzleşir
SOFT_THR = 0.30       # bulanık maskede eşik (<0.5: biraz büyür)
SOFT_CAP = 0.08       # en çok parça yüksekliğinin bu kadarı dışarı taşar
# Kat sayılar yukarıdakilerle çarpılır (kullanıcı 2026-11-24: 1.0 fazla, 0.7 iyi ama genelde 0.6; göğüs/popo
# belirgin karede artır — Haikyuu S4E9 Kanoka yakın planında göğüs hattı hâlâ okunuyordu)
SOFT_BASE = 0.6
SOFT_FOCUS = 1.5
SOFT_MIN_PX = 30      # küçültülmüş maskede bundan küçük parçalar olduğu gibi kalır


def soften(region: np.ndarray, k_: float = SOFT_BASE) -> np.ndarray:
    """Karartmayı bedene "tayt gibi" oturmaktan çıkarır: hatlar (göğüs, bel, kalça) silinir, kol/bacak yönü kalır.
    Agrawal & Narayanan 2011 (sıkı segmentasyon siluet bilgisini korur) ve Ruchaud & Dugelay (yerel dışbükey örtü)
    yaklaşımının pratik karşılığı. Parça başına, parçanın boyuna göre ölçeklenir (yakın/uzak plan aynı etki)."""
    H, W = region.shape
    sw, sh_ = max(1, W // SOFT_SCALE), max(1, H // SOFT_SCALE)
    small = cv2.resize(region.astype(np.uint8), (sw, sh_), interpolation=cv2.INTER_AREA)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(small, connectivity=8)
    out = small.astype(bool)
    for c in range(1, n):
        x, y, w_, h_, area = stats[c]
        if area < SOFT_MIN_PX:
            continue
        size = max(h_, w_ * 0.5)
        pad = int(size * k_ * (SOFT_CLOSE + 3 * SOFT_SIGMA)) + 2
        x0, y0, x1, y1 = max(0, x - pad), max(0, y - pad), min(sw, x + w_ + pad), min(sh_, y + h_ + pad)
        m = (lab[y0:y1, x0:x1] == c).astype(np.uint8)
        k = max(3, int(size * k_ * SOFT_CLOSE) | 1)
        m2 = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        soft = cv2.GaussianBlur(m2.astype(np.float32), (0, 0), max(1.0, size * k_ * SOFT_SIGMA)) > SOFT_THR
        kc = max(3, int(size * k_ * SOFT_CAP) | 1)
        soft &= cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kc, kc))).astype(bool)
        out[y0:y1, x0:x1] |= soft
    # Küçük maskeden büyütürken basamak kalmasın: kayan noktalı büyütüp eşikle (pürüzsüz kenar)
    big = cv2.resize(cv2.GaussianBlur(out.astype(np.float32), (0, 0), 0.8), (W, H), interpolation=cv2.INTER_LINEAR) > 0.5
    return big | region


def black_out(frame: np.ndarray, region: np.ndarray) -> np.ndarray:
    out = frame.copy()
    out[region] = 0
    return out


def blur_frame(frame: np.ndarray) -> np.ndarray:
    """Tüm kare: içerik seçilemeyecek kadar blur + karartma."""
    h, w = frame.shape[:2]
    small = cv2.resize(frame, (max(1, w // 24), max(1, h // 24)), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), 2)
    return (cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR) * 0.5).astype(np.uint8)
