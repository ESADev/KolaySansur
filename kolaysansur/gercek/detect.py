"""Bölge, kafa ve kare puanı dedektörleri.

- NudeNet v3.4 640m (notAI-tech, AGPL-3.0): açık/örtülü beden bölgeleri → anime booru_yolo sınıflarına eşlenir.
- deepghs/real_head_detection (YOLOv11 m): gerçek fotoğrafta kafa kutusu (anime head_detect'in muadili).
- Freepik/nsfw_image_detector (EVA02, MIT; sitatech ONNX fp16 portu): neutral/low/medium/high →
  anime dbrating sınıflarına (general/sensitive/questionable/explicit) eşlenir.
"""
from __future__ import annotations

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

from .. import gpu
from .models import fetch

NUDENET_SIZE = 640
NUDENET_LABELS = [
    "FEMALE_GENITALIA_COVERED", "FACE_FEMALE", "BUTTOCKS_EXPOSED", "FEMALE_BREAST_EXPOSED",
    "FEMALE_GENITALIA_EXPOSED", "MALE_BREAST_EXPOSED", "ANUS_EXPOSED", "FEET_EXPOSED", "BELLY_COVERED",
    "FEET_COVERED", "ARMPITS_COVERED", "ARMPITS_EXPOSED", "FACE_MALE", "BELLY_EXPOSED",
    "MALE_GENITALIA_EXPOSED", "ANUS_COVERED", "FEMALE_BREAST_COVERED", "BUTTOCKS_COVERED",
]
# NudeNet → anime booru_yolo sınıf adı (rules.BOORU ve decide.py bu adları kullanır):
# boob: açık göğüs, ass: açık popo, nopan: açık kasık, bust: örtülü göğüs (decide 'gogus' kuralı),
# butt: örtülü popo, belly: açık karın. Diğerleri (yüz, ayak, koltuk altı) karar vermiyor, saklanmıyor.
TO_BOORU = {
    "FEMALE_BREAST_EXPOSED": "boob", "BUTTOCKS_EXPOSED": "ass", "FEMALE_GENITALIA_EXPOSED": "nopan",
    "MALE_GENITALIA_EXPOSED": "nopan", "ANUS_EXPOSED": "nopan", "FEMALE_BREAST_COVERED": "bust",
    "BUTTOCKS_COVERED": "butt", "BELLY_EXPOSED": "belly", "MALE_BREAST_EXPOSED": "male_chest",
}
NUDENET_THR = 0.2

RATING_SIZE = 448
RATING_NAMES = ("general", "sensitive", "questionable", "explicit")   # neutral, low, medium, high
HEAD_REPO, HEAD_MODEL = "deepghs/real_head_detection", "head_detect_v0_m_yv11"


def _sess(name: str):
    path = str(fetch(name))
    so = ort.SessionOptions()
    so.log_severity_level = 3
    return ort.InferenceSession(path, so, providers=gpu.providers(path))


class NudeNet:
    def __init__(self):
        self.sess = _sess("nudenet")

    def __call__(self, img_bgr: np.ndarray, thr: float = NUDENET_THR) -> list[dict]:
        h, w = img_bgr.shape[:2]
        m = max(h, w)
        pad = np.zeros((m, m, 3), np.uint8)
        pad[:h, :w] = img_bgr
        x = cv2.resize(pad, (NUDENET_SIZE, NUDENET_SIZE), interpolation=cv2.INTER_LINEAR)
        x = cv2.cvtColor(x, cv2.COLOR_BGR2RGB).astype(np.float32).transpose(2, 0, 1)[None] / 255.0
        out = self.sess.run(None, {"images": x})[0][0].T            # (N, 22)
        sc = out[:, 4:]
        cls = sc.argmax(1)
        conf = sc.max(1)
        keep = conf >= thr
        if not keep.any():
            return []
        out, cls, conf = out[keep], cls[keep], conf[keep]
        r = m / NUDENET_SIZE
        boxes = np.stack([out[:, 0] - out[:, 2] / 2, out[:, 1] - out[:, 3] / 2,
                          out[:, 0] + out[:, 2] / 2, out[:, 1] + out[:, 3] / 2], 1) * r
        res = []
        for c in np.unique(cls):
            ii = np.nonzero(cls == c)[0]
            idx = cv2.dnn.NMSBoxes([[float(a), float(b), float(cc - a), float(d - b)] for a, b, cc, d in boxes[ii]],
                                   conf[ii].astype(float).tolist(), thr, 0.45)
            for j in np.asarray(idx, np.int64).reshape(-1):
                k = ii[j]
                name = TO_BOORU.get(NUDENET_LABELS[c])
                if name:
                    res.append({"cls": name, "score": round(float(conf[k]), 4),
                                "box": [float(v) for v in boxes[k]], "nn": NUDENET_LABELS[c]})
        return res


class Rating:
    def __init__(self):
        self.sess = _sess("freepik")
        self.inp = self.sess.get_inputs()[0].name

    def __call__(self, pil: Image.Image) -> dict[str, float]:
        x = np.asarray(pil.convert("RGB").resize((RATING_SIZE, RATING_SIZE), Image.BICUBIC), np.float32) / 255.0
        x = ((x - 0.5) / 0.5).transpose(2, 0, 1)[None]
        lg = self.sess.run(None, {self.inp: x.astype(np.float32)})[0][0].astype(np.float32)
        e = np.exp(lg - lg.max())
        p = e / e.sum()
        return {n: round(float(v), 4) for n, v in zip(RATING_NAMES, p)}


def heads(pil: Image.Image) -> list[list[float]]:
    from imgutils.generic.yolo import yolo_predict
    return [list(map(float, b)) for b, _, _ in yolo_predict(pil, HEAD_REPO, HEAD_MODEL)]
