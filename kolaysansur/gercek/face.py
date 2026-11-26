"""Yüz: SCRFD-10G (tespit + 5 nokta), ArcFace w600k_r50 (kimlik), genderage (cinsiyet + yaş).

Hepsi insightface buffalo_l (deepghs/insightface aynası). LİSANS: insightface modelleri "non-commercial
research only" — kişisel kullanım için. Dağıtım gerekirse kimlik için fal/AuraFace-v1 (Apache) ve
yüz için opencv YuNet (MIT) muadil (research/gercek/kisi-yuz-kimlik.md).

Ön işleme insightface python paketindeki (model_zoo/scrfd.py, arcface_onnx.py, attribute.py) ile aynı.
"""
from __future__ import annotations

import cv2
import numpy as np
import onnxruntime as ort

from .. import gpu
from .models import fetch

DET_SIZE = 640
DET_THR = 0.5
NMS_THR = 0.4
STRIDES = (8, 16, 32)
ANCHORS = 2
# ArcFace hizalama şablonu (112x112)
ARC_DST = np.array([[38.2946, 51.6963], [73.5318, 51.5014], [56.0252, 71.7366],
                    [41.5493, 92.3655], [70.7299, 92.2041]], np.float32)


def _sess(name: str):
    path = str(fetch(name))
    so = ort.SessionOptions()
    so.log_severity_level = 3
    return ort.InferenceSession(path, so, providers=gpu.providers(path))


class Faces:
    def __init__(self):
        self.det = _sess("scrfd")
        self.arc = _sess("arcface")
        self.ga = _sess("genderage")
        self._centers = {}

    # ------------------------------------------------------------------ tespit
    def detect(self, img_bgr: np.ndarray, thr: float = DET_THR) -> list[tuple[np.ndarray, float, np.ndarray]]:
        """[(kutu x1y1x2y2, skor, 5 nokta (5,2))] kare koordinatında."""
        h, w = img_bgr.shape[:2]
        scale = DET_SIZE / max(h, w)
        nh, nw = int(h * scale), int(w * scale)
        canvas = np.zeros((DET_SIZE, DET_SIZE, 3), np.uint8)
        canvas[:nh, :nw] = cv2.resize(img_bgr, (nw, nh))
        blob = cv2.dnn.blobFromImage(canvas, 1.0 / 128, (DET_SIZE, DET_SIZE), (127.5, 127.5, 127.5), swapRB=True)
        outs = self.det.run(None, {self.det.get_inputs()[0].name: blob})
        boxes, scores, kpss = [], [], []
        for k, s in enumerate(STRIDES):
            sc = outs[k].reshape(-1)
            bb = outs[k + 3] * s
            kp = outs[k + 6] * s
            fh = fw = DET_SIZE // s
            key = (fh, fw, s)
            if key not in self._centers:
                c = np.stack(np.mgrid[:fh, :fw][::-1], axis=-1).astype(np.float32).reshape(-1, 2) * s
                self._centers[key] = np.repeat(c, ANCHORS, axis=0)
            c = self._centers[key]
            keep = np.nonzero(sc >= thr)[0]
            if not len(keep):
                continue
            cc, b, p = c[keep], bb[keep], kp[keep].reshape(-1, 5, 2)
            boxes.append(np.stack([cc[:, 0] - b[:, 0], cc[:, 1] - b[:, 1], cc[:, 0] + b[:, 2], cc[:, 1] + b[:, 3]], 1))
            kpss.append(cc[:, None, :] + p)
            scores.append(sc[keep])
        if not scores:
            return []
        boxes = np.concatenate(boxes) / scale
        kpss = np.concatenate(kpss) / scale
        scores = np.concatenate(scores)
        idx = cv2.dnn.NMSBoxes([[float(a), float(b), float(c - a), float(d - b)] for a, b, c, d in boxes],
                               scores.astype(float).tolist(), thr, NMS_THR)
        idx = np.asarray(idx, np.int64).reshape(-1)
        return [(boxes[i], float(scores[i]), kpss[i]) for i in idx]

    # ------------------------------------------------------------------ kimlik / öznitelik
    def embed(self, img_bgr: np.ndarray, kps: np.ndarray) -> np.ndarray:
        M, _ = cv2.estimateAffinePartial2D(kps.astype(np.float32), ARC_DST, method=cv2.LMEDS)
        face = cv2.warpAffine(img_bgr, M, (112, 112), borderValue=0)
        blob = cv2.dnn.blobFromImage(face, 1.0 / 127.5, (112, 112), (127.5, 127.5, 127.5), swapRB=True)
        v = self.arc.run(None, {self.arc.get_inputs()[0].name: blob})[0][0]
        return v / (np.linalg.norm(v) + 1e-9)

    def gender_age(self, img_bgr: np.ndarray, box: np.ndarray) -> tuple[float, float]:
        """(erkek olasılığı 0-1, yaş). insightface attribute.py: kutu merkezli, kenar 1.5 kat, 96x96."""
        x1, y1, x2, y2 = box
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        s = 96 / (max(x2 - x1, y2 - y1) * 1.5)
        M = np.array([[s, 0, 48 - cx * s], [0, s, 48 - cy * s]], np.float32)
        face = cv2.warpAffine(img_bgr, M, (96, 96), borderValue=0)
        blob = cv2.dnn.blobFromImage(face, 1.0, (96, 96), (0, 0, 0), swapRB=True)
        p = self.ga.run(None, {self.ga.get_inputs()[0].name: blob})[0][0]
        e = np.exp(p[:2] - p[:2].max())
        return float(e[1] / e.sum()), float(p[2] * 100)


def identity_diff(a: np.ndarray, b: np.ndarray) -> float:
    """1 - kosinüs benzerliği (0: aynı kişi). Vektörler normalize."""
    return float(1.0 - np.dot(a.astype(np.float32), b.astype(np.float32)))
