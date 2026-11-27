"""Kişi örnek segmentasyonu: RTMDet-Ins (COCO, mmdeploy uçtan uca ONNX, Apache-2.0).

tori29umai/rtmdet-ins-onnx-person-masks. Ön işleme anime segmentörüyle aynı (BGR ortalama/sapma, en uzun
kenar 640, sağ-alt 114 dolgusu). Çıktı: dets (N,5) kare koordinatında + skor, labels (N,), masks (N,640,640)
sigmoid. Yalnız COCO 0 (person) tutulur; model kartının önerdiği maske örtüşme NMS'i uygulanır (aynı kişi iki
kez çıkabiliyor). Anime'deki ISNet inceltici anime çizimiyle eğitildi, burada kullanılmaz.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np
import onnxruntime as ort

from .. import gpu
from ..instances import Instance
from .models import fetch

SIZE = 640
MEAN = np.array([103.53, 116.28, 123.675], np.float32)
STD = np.array([57.375, 57.12, 58.395], np.float32)
PERSON = 0
SCORE_THR = 0.3          # model kartı önerisi (m)
MASK_OVERLAP_THR = 0.85  # iki maskenin küçüğünün bu kadarı örtüşüyorsa aynı kişi
MIN_AREA = 0.0005        # kare alanının bu payından küçük maske gürültü


@dataclass
class Weak:
    """Zayıf adaylar (SCORE_THR altı): yalnız kaybolan izin devamı olarak kullanılır (video.analyze_video)."""
    boxes: np.ndarray
    scores: np.ndarray
    _masks: list = field(default_factory=list)
    heads: list = field(default_factory=list)

    def masks(self, idx):
        return np.stack([self._masks[i] for i in idx]) if len(idx) else np.zeros((0, 1, 1), bool)


class PersonSeg:
    def __init__(self, score_thr: float = SCORE_THR):
        path = str(fetch("rtmdet_person"))
        so = ort.SessionOptions()
        so.log_severity_level = 3
        self.sess = ort.InferenceSession(path, so, providers=gpu.providers(path))
        self.score_thr = score_thr
        self._cpu = None

    def detect(self, img_bgr: np.ndarray, weak_thr: float = 0.1):
        h, w = img_bgr.shape[:2]
        scale = SIZE / max(h, w)
        nh, nw = int(h * scale + 0.5), int(w * scale + 0.5)
        canvas = np.full((SIZE, SIZE, 3), 114, np.uint8)
        canvas[:nh, :nw] = cv2.resize(img_bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
        x = ((canvas.astype(np.float32) - MEAN) / STD).transpose(2, 0, 1)[None]
        try:
            dets, labels, masks = self.sess.run(None, {"input": x})
        except Exception as e:  # GPU belleği yetmedi (A Beautiful Life klip 2771 ~1000. kare, 2026-11-27): o kare CPU'da
            if "alloc" not in str(e).lower():
                raise
            if self._cpu is None:
                so = ort.SessionOptions()
                so.log_severity_level = 3
                self._cpu = ort.InferenceSession(str(fetch("rtmdet_person")), so, providers=["CPUExecutionProvider"])
            dets, labels, masks = self._cpu.run(None, {"input": x})
        dets, labels, masks = dets[0], labels[0], masks[0]
        sel = np.nonzero((labels == PERSON) & (dets[:, 4] >= weak_thr))[0]
        sel = sel[np.argsort(-dets[sel, 4])]
        kept, kept_masks = [], []
        for i in sel:
            m = cv2.resize(masks[i, :nh, :nw], (w, h), interpolation=cv2.INTER_LINEAR) > 0.5
            area = m.sum()
            if area < MIN_AREA * h * w:
                continue
            dup = False
            for km in kept_masks:
                inter = np.logical_and(m, km).sum()
                if inter / max(min(area, km.sum()), 1) >= MASK_OVERLAP_THR:
                    dup = True
                    break
            if dup:
                continue
            kept.append(i)
            kept_masks.append(m)
        strong, weak_b, weak_s, weak_m = [], [], [], []
        for i, m in zip(kept, kept_masks):
            box = dets[i, :4] / scale
            box[[0, 2]] = box[[0, 2]].clip(0, w)
            box[[1, 3]] = box[[1, 3]].clip(0, h)
            if dets[i, 4] >= self.score_thr:
                strong.append(Instance(box, float(dets[i, 4]), m))
            else:
                weak_b.append(box)
                weak_s.append(float(dets[i, 4]))
                weak_m.append(m)
        weak = Weak(np.array(weak_b).reshape(-1, 4), np.array(weak_s), weak_m)
        return strong, weak

    def __call__(self, img_bgr):
        return self.detect(img_bgr)[0]
