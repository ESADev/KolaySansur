"""Anime karakter instance segmentasyonu (AnimeInsSeg, arXiv 2312.01943).

ONNX dönüşümü: Faor-Mati/anime-character-segmentation (orijinal: dreMaz/AnimeInstanceSegmentation
`rtmdetl_e60.ckpt` + `refine_last.ckpt`). ONNX yalnız ham head çıktısını veriyor; ön/son işleme
mmdet RTMDet-Ins ve CartoonSegmentation kaynağından birebir taşındı:

- Ön işleme: BGR, uzun kenar 640'a keep-ratio resize, sağ/alt 114 ile pad, mean/std (BGR sırası).
- Kutu: sigmoid(score) > score_thr, nms_pre 1000, prior + mesafe (stride ile çarpılmış), NMS 0.6.
- Maske: 8 prototip + 2 göreli koordinat → 3 katmanlı dinamik 1x1 conv (169 parametre).
- Refine: ISNet, girdi = BGR/255 + kaba maske, 720'ye küçült + sağ/alt pad, sigmoid > 0.3.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download

REPO = "Faor-Mati/anime-character-segmentation"
DET_FILE = "anime_segmentor_rtmdet_e60_simplified.onnx"
REFINE_FILE = "mask_refiner_isnetdis_refine_last_simplified.onnx"

DET_SIZE = 640
REFINE_SIZE = 720
MEAN = np.array([103.53, 116.28, 123.675], np.float32)  # BGR
STD = np.array([57.375, 57.12, 58.395], np.float32)
STRIDES = (8, 16, 32)
MASK_STRIDE = 8
# Dinamik conv: (8 proto + 2 koordinat) * 8, 8 * 8, 8 * 1 ağırlık; 8, 8, 1 bias
WEIGHT_NUMS = (80, 64, 8)
BIAS_NUMS = (8, 8, 1)


@dataclass
class Instance:
    box: np.ndarray   # (4,) x1, y1, x2, y2 orijinal görsel koordinatında
    score: float
    mask: np.ndarray  # (H, W) bool


def _providers() -> list:
    avail = ort.get_available_providers()
    return [p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in avail]


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def _nms(boxes: np.ndarray, scores: np.ndarray, iou_thr: float) -> np.ndarray:
    idx = cv2.dnn.NMSBoxes(
        [[float(x1), float(y1), float(x2 - x1), float(y2 - y1)] for x1, y1, x2, y2 in boxes],
        scores.astype(float).tolist(), 0.0, iou_thr,
    )
    return np.asarray(idx, dtype=np.int64).reshape(-1)


class AnimeInsSeg:
    def __init__(self, model_dir: str | Path | None = None, score_thr: float = 0.3,
                 refine: bool = True, mask_thr: float = 0.3):
        def get(name: str) -> str:
            if model_dir is not None and (Path(model_dir) / name).exists():
                return str(Path(model_dir) / name)
            return hf_hub_download(REPO, name)

        opts = ort.SessionOptions()
        opts.log_severity_level = 3
        self.det = ort.InferenceSession(get(DET_FILE), opts, providers=_providers())
        self.refiner = ort.InferenceSession(get(REFINE_FILE), opts, providers=_providers()) if refine else None
        self.score_thr = score_thr
        self.mask_thr = mask_thr
        self.out_names = [o.name for o in self.det.get_outputs()]

    # ------------------------------------------------------------------ detector
    def _preprocess(self, img_bgr: np.ndarray) -> tuple[np.ndarray, float]:
        h, w = img_bgr.shape[:2]
        scale = DET_SIZE / max(h, w)
        nh, nw = int(h * scale + 0.5), int(w * scale + 0.5)
        resized = cv2.resize(img_bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
        canvas = np.full((DET_SIZE, DET_SIZE, 3), 114, np.uint8)
        canvas[:nh, :nw] = resized
        x = (canvas.astype(np.float32) - MEAN) / STD
        return x.transpose(2, 0, 1)[None], scale

    def _decode(self, outs: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        scores, boxes, kernels, priors = [], [], [], []
        for s in STRIDES:
            sc = outs[f"scores.stride{s}"][0, 0]           # (h, w)
            bb = outs[f"bboxes.stride{s}"][0]              # (4, h, w)
            co = outs[f"coeffs.stride{s}"][0]              # (169, h, w)
            hh, ww = sc.shape
            ys, xs = np.mgrid[0:hh, 0:ww]
            px, py = (xs * s).reshape(-1), (ys * s).reshape(-1)  # MlvlPointGenerator offset=0
            sc = _sigmoid(sc.reshape(-1))
            keep = sc > 0.05
            if not keep.any():
                continue
            d = bb.reshape(4, -1)[:, keep]
            px, py = px[keep], py[keep]
            boxes.append(np.stack([px - d[0], py - d[1], px + d[2], py + d[3]], 1))
            scores.append(sc[keep])
            kernels.append(co.reshape(co.shape[0], -1)[:, keep].T)
            priors.append(np.stack([px, py, np.full_like(px, s), np.full_like(px, s)], 1))
        if not scores:
            z = np.zeros((0,))
            return z.reshape(0, 4), z, z.reshape(0, 169), z.reshape(0, 4)
        scores = np.concatenate(scores)
        order = np.argsort(-scores)[:1000]
        return (np.concatenate(boxes)[order], scores[order],
                np.concatenate(kernels)[order], np.concatenate(priors)[order].astype(np.float32))

    @staticmethod
    def _mask_logits(proto: np.ndarray, kernels: np.ndarray, priors: np.ndarray) -> np.ndarray:
        """proto (8, h, w), kernels (n, 169), priors (n, 4) → (n, h, w) logit."""
        _, h, w = proto.shape
        ys, xs = np.mgrid[0:h, 0:w]
        coord = np.stack([xs.reshape(-1) * MASK_STRIDE, ys.reshape(-1) * MASK_STRIDE], 1)  # (hw, 2)
        n = len(kernels)
        rel = (priors[:, None, :2] - coord[None]) / (priors[:, None, 2:3] * 8)              # (n, hw, 2)
        feat = np.concatenate([rel.transpose(0, 2, 1),
                               np.broadcast_to(proto.reshape(1, 8, -1), (n, 8, h * w))], 1)  # (n, 10, hw)
        splits = np.cumsum(WEIGHT_NUMS + BIAS_NUMS)[:-1]
        parts = np.split(kernels, splits, axis=1)
        ws, bs = parts[:3], parts[3:]
        x = feat
        for i in range(3):
            out_c = 8 if i < 2 else 1
            wgt = ws[i].reshape(n, out_c, -1)
            x = np.einsum("noc,nck->nok", wgt, x) + bs[i].reshape(n, out_c, 1)
            if i < 2:
                x = np.maximum(x, 0)
        return x.reshape(n, h, w)

    # ------------------------------------------------------------------ refine
    def _refine(self, img_bgr: np.ndarray, masks: np.ndarray) -> np.ndarray:
        h, w = img_bgr.shape[:2]
        r = REFINE_SIZE / max(h, w)  # scaledown_maxsize: yalnız küçültür
        nh, nw = h, w
        if r < 1:
            if h > w:
                nh, nw = REFINE_SIZE, max(1, int(round(w * r)))
            else:
                nh, nw = max(1, int(round(h * r))), REFINE_SIZE
        img = np.zeros((REFINE_SIZE, REFINE_SIZE, 3), np.float32)
        img[:nh, :nw] = cv2.resize(img_bgr, (nw, nh)).astype(np.float32) / 255.0
        img = img.transpose(2, 0, 1)
        out = []
        # Tek tek: RTX 4070 8 GB'ta 4'lü batch ölçümde %50 daha yavaştı (208 → 313 ms)
        for m in masks:
            seg = np.zeros((REFINE_SIZE, REFINE_SIZE), np.float32)
            seg[:nh, :nw] = cv2.resize(m.astype(np.float32), (nw, nh))
            x = np.concatenate([img, seg[None]])[None]
            pred = self.refiner.run(["mask_d1"], {"input": x})[0][0, 0]
            pred = _sigmoid(pred)[:nh, :nw]
            out.append(cv2.resize(pred, (w, h), interpolation=cv2.INTER_LINEAR) > self.mask_thr)
        return np.stack(out)

    # ------------------------------------------------------------------ public
    def _masks(self, img_bgr, outs, kernels, priors, scale) -> np.ndarray:
        h, w = img_bgr.shape[:2]
        logits = self._mask_logits(outs["mask_proto"][0], kernels, priors)        # (n, 80, 80)
        nh, nw = int(h * scale + 0.5), int(w * scale + 0.5)
        masks = []
        for lg in logits:
            up = cv2.resize(lg, (DET_SIZE, DET_SIZE), interpolation=cv2.INTER_LINEAR)[:nh, :nw]
            masks.append(cv2.resize(up, (w, h), interpolation=cv2.INTER_LINEAR) > 0)  # sigmoid > 0.5
        masks = np.stack(masks)
        if self.refiner is not None:
            masks = self._refine(img_bgr, masks)
        return masks

    def detect(self, img_bgr: np.ndarray, weak_thr: float = 0.04) -> tuple[list[Instance], "WeakCandidates"]:
        """Güçlü örnekler (score > score_thr, maskeli) + zayıf adaylar (weak_thr..score_thr, maske
        istenince hesaplanır). Zayıf aday tek başına güvenilmez; yalnız kaybolan bir izin devamı
        olarak kullanılır (bkz. video.analyze_video)."""
        h, w = img_bgr.shape[:2]
        x, scale = self._preprocess(img_bgr)
        outs = dict(zip(self.out_names, self.det.run(None, {"input": x})))
        boxes, scores, kernels, priors = self._decode(outs)
        empty = WeakCandidates(self, img_bgr, outs, scale, np.zeros((0, 4)), np.zeros(0), None, None)
        if len(scores) == 0:
            return [], empty
        keep = _nms(boxes, scores, 0.6)[:100]
        boxes, scores, kernels, priors = boxes[keep], scores[keep], kernels[keep], priors[keep]
        sb = boxes / scale
        sb[:, [0, 2]] = sb[:, [0, 2]].clip(0, w)
        sb[:, [1, 3]] = sb[:, [1, 3]].clip(0, h)
        strong, weak = scores > self.score_thr, (scores >= weak_thr) & (scores <= self.score_thr)
        cand = WeakCandidates(self, img_bgr, outs, scale, sb[weak], scores[weak], kernels[weak], priors[weak])
        if not strong.any():
            return [], cand
        masks = self._masks(img_bgr, outs, kernels[strong], priors[strong], scale)
        return [Instance(b, float(s), m) for b, s, m in zip(sb[strong], scores[strong], masks)], cand

    def __call__(self, img_bgr: np.ndarray) -> list[Instance]:
        return self.detect(img_bgr)[0]


@dataclass
class WeakCandidates:
    seg: "AnimeInsSeg"
    img: np.ndarray
    outs: dict
    scale: float
    boxes: np.ndarray        # (n, 4) orijinal koordinat
    scores: np.ndarray
    kernels: np.ndarray | None
    priors: np.ndarray | None

    def masks(self, idx: list[int]) -> np.ndarray:
        return self.seg._masks(self.img, self.outs, self.kernels[idx], self.priors[idx], self.scale)
