"""Saf mantık testleri (model/video gerektirmez). Çalıştırma: .venv/bin/python tests/test_mantik.py

Bant/maske regresyonu ayrı: tools/bant_regresyon.py (BB çalışma klasörü gerekir).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kolaysansur.gercek import avret as A          # noqa: E402
from kolaysansur.video import disref_suz           # noqa: E402


def test_disref_sozlu_atlatmaz():
    dr = [(10.0, 20.0, "1764:sex 2"), (30.0, 131.0, "1401:sex 2 (verbal)"), (40.0, 45.0, "1401:nudity 3 (Verbal)")]
    assert disref_suz(dr, [], sozlu=False) == [(10.0, 20.0, "1764:sex 2")]
    assert disref_suz(dr, [], sozlu=True) == dr            # KS_DISREF_SOZLU=1: eski davranış


def test_disref_kullanici_istisnasi():
    dr = [(1276.6, 1281.2, "1764:sex 2"), (1578.0, 1589.0, "1764:sex 2 (nudity)")]
    haric = [[1276.0, 1282.5, "el hareketi"]]
    assert disref_suz(dr, haric, sozlu=False) == [(1578.0, 1589.0, "1764:sex 2 (nudity)")]
    # Yalnız örtüşme düşer; uç uca değen aralık kalır
    assert disref_suz([(1282.5, 1290.0, "x")], haric, sozlu=False) == [(1282.5, 1290.0, "x")]


def test_kaydir():
    m = np.zeros((6, 8), bool)
    m[2:4, 3:5] = True
    s = A._kaydir(m, 2, -1)
    assert s.sum() == m.sum() and s[1:3, 5:7].all()
    assert A._kaydir(m, 10, 0).sum() == 0                # tamamen dışarı
    assert A._kaydir(m, -4, 0).sum() == 2                # yarısı taşar
    assert (A._kaydir(m, 0, 0) == m).all()


def test_giyinik_imzasi():
    iz = lambda **t: {"samples": [{"tags": dict(t)} for _ in range(3)]}
    assert A._giyinik(iz(jeans=0.3))
    assert A._giyinik(iz(red_shirt=0.2))
    assert A._giyinik(iz(pants=0.5))
    assert not A._giyinik(iz(pants=0.3, underwear=0.6))
    assert not A._giyinik(iz(denim=0.9))                 # kot önlük: denim imza değil (BB 2881)


if __name__ == "__main__":
    n = 0
    for ad, f in sorted(globals().items()):
        if ad.startswith("test_") and callable(f):
            f()
            n += 1
            print("OK", ad)
    print(f"{n} test geçti")
