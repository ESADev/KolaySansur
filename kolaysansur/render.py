"""Sansürü kareye uygular."""
from __future__ import annotations

import cv2
import numpy as np


def body_mask(mask: np.ndarray, heads: list[list[float]], grow: float = 0.012) -> np.ndarray:
    """Karakter maskesi (biraz genişletilmiş) eksi kafa kutuları → karartılacak alan."""
    h, w = mask.shape
    k = max(3, int(max(h, w) * grow) | 1)
    out = cv2.dilate(mask.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    for x1, y1, x2, y2 in heads:
        out[int(max(y1, 0)):int(min(y2, h)), int(max(x1, 0)):int(min(x2, w))] = 0
    return out.astype(bool)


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
