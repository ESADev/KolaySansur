"""Gömülü (hardsub) altyazıyı karartmanın üstüne geri çizme.

animecix bölümleri altyazısı videoya yakılmış geliyor; karakter karartılınca altyazı da kararıyordu.
Altyazı satırı: alt bantta, beyaz/açık dolgu + koyu kenarlık, çok sayıda harf boyutunda parça, birkaç
kare boyunca aynı yerde aynı şekil. Bu dördü birlikte beyaz el/gömlek gibi tek parça nesneleri eler.

Render başında scan() videoya örnek karelerden bakar; altyazı yoksa katman hiç çalışmaz.
"""
from __future__ import annotations

import cv2
import numpy as np

BAND = 0.70          # karenin bu oranından aşağısı altyazı bandı
V_FILL = 190         # dolgu parlaklığı
S_FILL = 35          # dolgu doygunluğu üst sınırı (beyaz; MHA 4:13 pembe arka plan ~50, harf ~11)
V_EDGE = 80          # kenarlık karanlığı
TOP_BAND = 0.18      # üstte de altyazı olabilir (alt bantta dizgi varken)
LETTER_HMAX = 0.07   # harf yüksekliği kare yüksekliğine göre
LETTER_HMIN = 0.012
RING_DARK = 0.6      # harfin çevresindeki halkanın en az bu kadarı koyu
MIN_LETTERS = 4      # bir satırda en az bu kadar harf parçası
STABLE_IOU = 0.8     # önceki karedeki satırla dolgu örtüşmesi (aynı yazı)
SCAN_FRAMES = 160
SCAN_MIN = 0.03
SCAN_SURE = 8       # bu kadar kararlı satır görülünce tarama erken biter      # örnek karelerin en az bu kadarında satır görülmezse altyazı yok sayılır


def _band_lines(band: np.ndarray, h: int, w: int) -> list:
    """Bir banttaki satırlar. Önce harf: kenarlığı (1-2 px halka) çoğunlukla koyu, küçük, açık renkli
    parça. Sonra aynı yükseklikte ve yakın harfler satıra toplanır. Harften başlamak, altyazı beyaz bir
    yüzün/gömleğin üstüne binince satırın o alanla tek parça olup elenmesini önler (MHA S3E02 10:02)."""
    hsv = cv2.cvtColor(band, cv2.COLOR_BGR2HSV)
    v, s = hsv[..., 2], hsv[..., 1]
    fill = (v > V_FILL) & (s < S_FILL)
    edge = v < V_EDGE
    near_dark = cv2.dilate(edge.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    n, cc, st, _ = cv2.connectedComponentsWithStats(fill.astype(np.uint8), connectivity=4)
    hmax, hmin = h * LETTER_HMAX, h * LETTER_HMIN
    letters, marks = [], []
    for k in range(1, n):
        x, y, ww, hh, a = st[k]
        small = hh < hmin and ww < hmin * 1.5 and a >= 2
        if not small and (not (hmin <= hh <= hmax) or ww > hmax * 1.6 or a < 8):
            continue
        x0, y0, x1, y1 = max(x - 3, 0), max(y - 3, 0), min(x + ww + 3, band.shape[1]), min(y + hh + 3, band.shape[0])
        comp = cc[y0:y1, x0:x1] == k
        ring = cv2.dilate(comp.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & ~comp   # ince kenarlık: 1 px
        # Halka pikselinin kendisi ya da hemen dışı koyu: ince kenarlık (MHA 4:13) ve harfle kenarlık
        # arasında yumuşatılmış gri piksel olan yazı tipi (Haikyuu) birlikte geçer
        if ring.sum() == 0 or near_dark[y0:y1, x0:x1][ring].mean() < RING_DARK:
            continue
        (marks if small else letters).append((x, y, ww, hh, k))
    # Satır: dikey aralıkları örtüşen, yatayda yakın harfler
    letters.sort()
    lines: list[list] = []
    for L in letters:
        x, y, ww, hh, _ = L
        for ln in lines:
            lx = max(q[0] + q[2] for q in ln)
            ly0, ly1 = min(q[1] for q in ln), max(q[1] + q[3] for q in ln)
            lh = ly1 - ly0
            if x - lx <= max(lh, hh) * 1.5 and min(ly1, y + hh) - max(ly0, y) >= 0.4 * min(lh, hh):
                ln.append(L)
                break
        else:
            lines.append([L])
    out = []
    for ln in lines:
        if len(ln) < MIN_LETTERS:
            continue
        x0 = min(q[0] for q in ln); y0 = min(q[1] for q in ln)
        x1 = max(q[0] + q[2] for q in ln); y1 = max(q[1] + q[3] for q in ln)
        if x1 - x0 < w * 0.04:
            continue
        # Harften küçük işaretler (i noktası, ğ şapkası, virgül): satır kutusunun içinde ya da hemen üstünde
        lh = y1 - y0
        ks = [q[4] for q in ln] + [k for (mx, my, mw, mh, k) in marks
                                   if x0 <= mx and mx + mw <= x1 and y0 - 0.5 * lh <= my and my + mh <= y1 + 0.3 * lh]
        lm = np.isin(cc, ks)
        grow = cv2.dilate(lm.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        out.append(((x0, y0, x1 - x0, y1 - y0), grow & (fill | edge), lm))
    return out


def _lines(img: np.ndarray) -> list:
    """Alt ve üst bant satırları, tam kare koordinatlarında: (kutu, geri çizilecek maske, harf maskesi)."""
    h, w = img.shape[:2]
    out = []
    for y0, y1 in ((int(h * BAND), h), (0, int(h * TOP_BAND))):
        for (x, y, ww, hh), m, lm in _band_lines(img[y0:y1], h, w):
            M = np.zeros((h, w), bool); M[y0:y1] = m
            L = np.zeros((h, w), bool); L[y0:y1] = lm
            out.append(((x, y + y0, ww, hh), M, L))
    return out


class HardsubGuard:
    """Kare kare kullanılır (sırayla). mask(img) → geri çizilecek altyazı pikselleri (tam kare, bool)."""

    def __init__(self):
        self.prev: list = []

    def mask(self, img: np.ndarray) -> np.ndarray:
        h, w = img.shape[:2]
        cur = _lines(img)
        full = np.zeros((h, w), bool)
        for (x, y, ww, hh), m, lm in cur:
            for (px, py, pw, ph), _, pl in self.prev:
                # Aynı satır: kutular örtüşüyor ve harf dolgusu büyük ölçüde aynı
                if abs(px - x) > ww * 0.15 or abs(py - y) > hh * 0.5 or abs(pw - ww) > ww * 0.15:
                    continue
                inter, uni = (lm & pl).sum(), (lm | pl).sum()
                if uni and inter / uni >= STABLE_IOU:
                    full |= m
                    break
        self.prev = cur
        return full


def scan(video: str, frames_total: int) -> bool:
    """Videoda gömülü altyazı var mı: eşit aralıklı örnek kare çiftlerinde kararlı satır oranı."""
    cap = cv2.VideoCapture(video)
    hits = n = 0
    for f in np.linspace(frames_total * 0.05, frames_total * 0.95, SCAN_FRAMES).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(f))
        ok1, a = cap.read()
        ok2, b = cap.read()
        if not (ok1 and ok2):
            continue
        g = HardsubGuard()
        g.mask(a)
        hits += g.mask(b).any()
        n += 1
        if hits >= SCAN_SURE:
            break   # yeterince kanıt: altyazılı videoda taramanın çoğu atlanır
    if hits >= SCAN_SURE:
        cap.release()
        return True
    cap.release()
    return n > 0 and hits / n >= SCAN_MIN
