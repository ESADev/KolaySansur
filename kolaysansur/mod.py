"""Çalışma modu: aynı boru hattı (izleme, karar, render) iki ayrı model takımıyla çalışır.

- `anime`  : imgutils/deepghs modelleri (AnimeInsSeg, WD tagger, CCIP, anime kafa/yüz dedektörü).
- `gercek` : canlı çekim film ve diziler için muadil modeller (kolaysansur/gercek/).

Mod analiz sırasında seçilir ve analysis.json'a "mod" olarak yazılır; render ve karar aynı modun
kimlik/yüz/kafa fonksiyonlarını oradan seçer. Kurallar (rules.py, decide.py) iki modda ortaktır:
gerçek mod modellerinin çıktısını aynı etiket sözlüğüne (1girl, sleeveless, miniskirt...) çevirir.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

MODES = ("anime", "gercek")


class AnimeBackend:
    name = "anime"

    def analyzer(self):
        from .analyze import Analyzer
        return Analyzer()

    # ---- kimlik (CCIP)
    def identity(self, crop) -> np.ndarray:
        from imgutils.metrics import ccip_extract_feature
        return ccip_extract_feature(crop)

    def identity_diff(self, a, b) -> float:
        from imgutils.metrics import ccip_difference
        return float(ccip_difference(a, b))

    def identity_batch(self, feats) -> np.ndarray:
        from imgutils.metrics import ccip_batch_differences
        return ccip_batch_differences(feats)

    def identity_threshold(self) -> float:
        from imgutils.metrics import ccip_default_threshold
        return ccip_default_threshold()

    # ---- render sırasında kafa/yüz
    def heads(self, pil) -> list[list[float]]:
        from imgutils.detect.head import detect_heads
        from .analyze import HEAD_MODEL
        return [list(map(float, hb)) for hb, _, _ in detect_heads(pil, model_name=HEAD_MODEL)]

    def faces(self, pil) -> list[list[float]]:
        from imgutils.detect.face import detect_faces
        return [list(map(float, b)) for b, _, _ in detect_faces(pil)]


@lru_cache(maxsize=None)
def backend(name: str | None = None):
    name = name or "anime"
    if name == "anime":
        return AnimeBackend()
    if name == "gercek":
        from .gercek.backend import GercekBackend
        return GercekBackend()
    raise ValueError(f"bilinmeyen mod: {name} (seçenekler: {', '.join(MODES)})")


def of(analysis: dict):
    """Analizin üretildiği modun arka ucu (eski analizlerde alan yok: anime)."""
    return backend(analysis.get("mod", "anime"))
