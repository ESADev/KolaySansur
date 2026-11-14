"""SAM 2.1 Hiera-Tiny ile maske yayılımı (bellek modülleriyle video takibi).

ONNX dönüşümü: square-zero-labs/sam2.1-tiny-video-onnx (Apache-2.0, transformers Sam2VideoModel'den).
Döngü README'deki tarifin ve orijinal SAM2 `_prepare_memory_conditioned_features`'ın birebir taşıması:

- Ön işleme: RGB, en-boy oranı korunmadan 1024x1024'e resize, /255, ImageNet mean/std.
- Tohum karesi: vision_encoder → decoder (`feats2_no_mem` + nokta istemleri) → memory_encoder
  (binarize=1) → koşullu bellek. Decoder maske istemi almadığından istemler tohum maskesinden türetilir.
- Sonraki kareler: bellek bankası = koşullu bellek (zamansal PE satırı 6) + en çok 6 yakın kare belleği
  (d kare öncesi → satır d-1); 7 bloğa en yenisi tekrarlanarak doldurulur. 16 nesne işaretçisi
  (koşullu + en çok 15 yakın), her biri 4x64 jetona bölünür; konumları pointer_tpos(d / (min(N,16)-1)).
  memory_attention → decoder (tek dolgu noktası, etiket -1) → memory_encoder (binarize=0).
- Geri yön, kare listesi ters çevrilerek aynı döngüyle yürütülür (orijinaldeki reverse takibin eşdeğeri).
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download

REPO = "square-zero-labs/sam2.1-tiny-video-onnx"
GRAPHS = ("vision_encoder", "mask_decoder", "memory_encoder", "memory_attention", "pointer_tpos")

IMG = 1024
FEAT = 64            # 64x64 = 4096 bellek jetonu / kare
NUM_MASKMEM = 7      # 1 koşullu + 6 yakın kare
MAX_PTRS = 16
PTR_SPLIT = 4        # 256 boyutlu işaretçi → 4 x 64 jeton
# Bellek kodlayıcıya giden "kesin maske" logit'i (orijinaldeki mask_as_output: 20 * m - 10)
MASK_LOGIT = 10.0
# Tohum istem adayları (nokta sayısı, kutu). Ölçüm (kny_odak, 4 iz): kutu tek başına noktalardan
# belirgin iyi (IoU 0.76-0.96 vs 0.12-0.68); -1 dolgu noktası eklemek noktaları kötüleştirdi.
SEED_PROMPTS = ((0, True), (3, True), (5, True), (3, False))


def _providers() -> list:
    avail = ort.get_available_providers()
    return [p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in avail]


def _sigmoid(x: float) -> float:
    return float(1.0 / (1.0 + np.exp(-x)))


def _flat(x: np.ndarray) -> np.ndarray:
    """[1, C, 64, 64] → [4096, 1, C] (SAM2'nin flatten(2).permute(2, 0, 1) düzeni)."""
    return np.ascontiguousarray(x.reshape(x.shape[1], -1).T[:, None, :])


def seed_prompts(mask: np.ndarray, n_points: int = 3, box: bool = False, max_comps: int = 3):
    """Tohum maskesinden nokta istemleri: en büyük bileşenlerde mesafe dönüşümü tepeleri.

    Noktalar birbirinden uzak seçilir (seçilen noktanın çevresi bastırılır), bileşenlere alanlarıyla
    orantılı dağıtılır; her bileşen en az bir nokta alır. `box=True` ise maskenin kutusu SAM'deki gibi
    etiket 2/3 köşe noktaları olarak eklenir. Koordinatlar maskenin kendi çözünürlüğünde (x, y).
    """
    m = mask.astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    if n <= 1:
        return np.zeros((0, 2), np.float32), np.zeros((0,), np.int32)
    pts = []
    order = np.argsort(-stats[1:, cv2.CC_STAT_AREA])[:max_comps] + 1
    areas = stats[order, cv2.CC_STAT_AREA].astype(np.float64)
    # Çok küçük kırıntılara nokta harcama (en büyüğün %5'inden küçükler)
    order = order[areas >= 0.05 * areas[0]]
    areas = areas[: len(order)]
    quota = np.maximum(1, np.round(n_points * areas / areas.sum())).astype(int) if n_points else []
    for comp, q in zip(order, quota):
        dist = cv2.distanceTransform((lab == comp).astype(np.uint8), cv2.DIST_L2, 5)
        for _ in range(q):
            y, x = np.unravel_index(int(np.argmax(dist)), dist.shape)
            r = float(dist[y, x])
            if r <= 0:
                break
            pts.append((x, y))
            # Seçilen noktanın çevresini bastır: sonraki nokta bileşenin başka bölgesine düşsün
            cv2.circle(dist, (int(x), int(y)), int(max(3.0, 2.5 * r)), 0, -1)
    labels = [1] * len(pts)
    if box:
        ys, xs = np.nonzero(m)
        pts += [(xs.min(), ys.min()), (xs.max(), ys.max())]
        labels += [2, 3]
    return np.asarray(pts, np.float32), np.asarray(labels, np.int32)


class Sam2Propagator:
    def __init__(self, model_dir=None, prompts=SEED_PROMPTS, seed_memory: str = "mask"):
        """model_dir: içinde onnx/*.onnx ve constants.json olan klasör; yoksa HF'den indirilir.

        prompts: denenecek (nokta sayısı, kutu) istem setleri; tohum maskesine IoU'su en yüksek olan
        seçilir (yalnız decoder koşar, aday başına birkaç ms). seed_memory: "mask" → koşullu bellek
        tohum maskesinin kendisinden (orijinaldeki add_new_mask yolu), "decoded" → seçilen istemin
        decoder maskesinden kodlanır. İşaretçi her iki durumda da seçilen istemin decoder'ından gelir.
        """
        if model_dir is None:
            files = [f"onnx/{g}.onnx" for g in GRAPHS] + ["constants.json"]
            model_dir = Path(hf_hub_download(REPO, files[-1])).parent
            for f in files[:-1]:
                hf_hub_download(REPO, f)
        model_dir = Path(model_dir)
        consts = json.loads((model_dir / "constants.json").read_text())
        self.tpe = np.asarray(consts["memory_temporal_positional_encoding"], np.float32)  # (7, 64)
        self.mean = np.asarray(consts["image_mean"], np.float32) * 255
        self.std = np.asarray(consts["image_std"], np.float32) * 255
        opts = ort.SessionOptions()
        opts.log_severity_level = 3
        cuda = {"arena_extend_strategy": "kSameAsRequested", "cudnn_conv_algo_search": "HEURISTIC"}
        provs = [(p, cuda) if p == "CUDAExecutionProvider" else p for p in _providers()]
        self.s = {g: ort.InferenceSession(str(model_dir / "onnx" / f"{g}.onnx"), opts, providers=provs)
                  for g in GRAPHS}
        self.prompts, self.seed_memory = prompts, seed_memory
        self.timing = {"encoder": [], "rest": []}   # kare başına ms
        self.seed_iou = None                         # tohum karesinde decoder maskesi vs tohum maskesi
        self.seed_prompt = None                      # seçilen (nokta sayısı, kutu)

    # --- ağ adımları -------------------------------------------------------------------------
    def _encode(self, frame: np.ndarray) -> dict:
        t = time.perf_counter()
        rgb = cv2.resize(frame, (IMG, IMG), interpolation=cv2.INTER_LINEAR)[:, :, ::-1].astype(np.float32)
        x = ((rgb - self.mean) / self.std).transpose(2, 0, 1)[None]
        names = [o.name for o in self.s["vision_encoder"].get_outputs()]
        out = dict(zip(names, self.s["vision_encoder"].run(None, {"pixel_values": np.ascontiguousarray(x)})))
        self.timing["encoder"].append((time.perf_counter() - t) * 1000)
        return out

    def _decode(self, f: dict, feats2: np.ndarray, pts: np.ndarray, labels: np.ndarray):
        lo, hi, iou, score, ptr = self.s["mask_decoder"].run(None, {
            "feats0": f["feats0"], "feats1": f["feats1"], "feats2_cond": feats2,
            "input_points": pts.reshape(1, 1, -1, 2).astype(np.float32),
            "input_labels": labels.reshape(1, 1, -1).astype(np.int32),
        })
        return hi, float(score.reshape(-1)[0]), ptr.reshape(256)

    def _memory(self, f: dict, hi: np.ndarray, score: float, binarize: float):
        tok, pos = self.s["memory_encoder"].run(None, {
            "feats2": f["feats2"], "high_res_mask": hi.astype(np.float32),
            "object_score_logits": np.array([[score]], np.float32), "binarize": np.array(binarize, np.float32),
        })
        return tok, pos

    @staticmethod
    def _to_frame(hi: np.ndarray, shape) -> np.ndarray:
        h, w = shape[:2]
        return cv2.resize(hi[0, 0], (w, h), interpolation=cv2.INTER_LINEAR) > 0

    # --- tohum -----------------------------------------------------------------------------
    def _seed(self, frame: np.ndarray, seed_mask: np.ndarray):
        f = self._encode(frame)
        t = time.perf_counter()
        sm = seed_mask.astype(bool)
        # Nokta koordinatları 1024'lük girdi uzayında (HF işlemcisinin _normalize_coordinates'i gibi)
        scale = np.array([IMG / sm.shape[1], IMG / sm.shape[0]], np.float32)
        best = None
        for n_points, box in self.prompts:
            pts, labels = seed_prompts(sm, n_points, box)
            if not len(pts):
                continue
            hi, score, ptr = self._decode(f, f["feats2_no_mem"], pts * scale, labels)
            dec = self._to_frame(hi, sm.shape)
            union = np.logical_or(dec, sm).sum()
            iou = float(np.logical_and(dec, sm).sum() / union) if union else 0.0
            if best is None or iou > best[0]:
                best = (iou, hi, score, ptr, dec, (n_points, box))
        self.seed_iou, hi, score, ptr, dec, self.seed_prompt = best
        if self.seed_memory == "mask":
            m = cv2.resize(sm.astype(np.float32), (IMG, IMG), interpolation=cv2.INTER_LINEAR) > 0.5
            hi = np.where(m, MASK_LOGIT, -MASK_LOGIT).astype(np.float32)[None, None]
            score = MASK_LOGIT if m.any() else -MASK_LOGIT
        tok, pos = self._memory(f, hi, score, 1.0)
        self.timing["rest"].append((time.perf_counter() - t) * 1000)
        out_mask = sm if self.seed_memory == "mask" else dec
        h, w = frame.shape[:2]
        if out_mask.shape != (h, w):
            out_mask = cv2.resize(out_mask.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST) > 0
        return (tok, pos, ptr), (out_mask, _sigmoid(score))

    # --- takip döngüsü -----------------------------------------------------------------------
    def _track(self, frames: list[np.ndarray], cond, n_total: int) -> list[tuple[np.ndarray, float]]:
        """frames[0] tohum karesi (zaten işlendi); frames[1:] için sırayla maske üretir."""
        cond_tok, cond_pos, cond_ptr = cond
        max_ptrs = min(n_total, MAX_PTRS)
        t_div = max(max_ptrs - 1, 1)
        hist: dict[int, tuple] = {}   # yerel indeks → (bellek jetonu, bellek konumu, işaretçi)
        pad_pt = np.zeros((1, 2), np.float32)
        pad_lb = np.array([-1], np.int32)
        res = []
        for i in range(1, len(frames)):
            f = self._encode(frames[i])
            t = time.perf_counter()
            # Bellek bankası: koşullu (satır 6) + eskiden yeniye yakın kareler (d kare önce → satır d-1)
            toks, poss = [cond_tok], [cond_pos + self.tpe[NUM_MASKMEM - 1]]
            for d in range(NUM_MASKMEM - 1, 0, -1):
                if i - d in hist:
                    tk, ps, _ = hist[i - d]
                    toks.append(tk)
                    poss.append(ps + self.tpe[d - 1])
            while len(toks) < NUM_MASKMEM:   # sabit şekil: en yeniyi tekrarla
                toks.append(toks[-1])
                poss.append(poss[-1])
            # Nesne işaretçileri: koşullu (uzaklık i) + en çok max_ptrs-1 yakın kare (uzaklık d)
            ptrs, diffs = [cond_ptr], [float(i)]
            for d in range(1, max_ptrs):
                if i - d in hist:
                    ptrs.append(hist[i - d][2])
                    diffs.append(float(d))
            while len(ptrs) < MAX_PTRS:
                ptrs.append(ptrs[-1])
                diffs.append(diffs[-1])
            ppos = self.s["pointer_tpos"].run(None, {"normalized_diffs": np.asarray(diffs, np.float32) / t_div})[0]
            ptok = np.stack(ptrs).reshape(MAX_PTRS * PTR_SPLIT, 1, 64)
            ppos = np.repeat(ppos, PTR_SPLIT, axis=0)[:, None, :]
            memory = np.concatenate(toks + [ptok], 0).astype(np.float32)
            memory_pos = np.concatenate(poss + [ppos], 0).astype(np.float32)
            feats = self.s["memory_attention"].run(None, {
                "current_vision_features": _flat(f["feats2"]),
                "current_vision_position_embeddings": _flat(f["vision_pos_embed"]),
                "memory": memory, "memory_pos": memory_pos,
            })[0]
            hi, score, ptr = self._decode(f, feats, pad_pt, pad_lb)
            tok, pos = self._memory(f, hi, score, 0.0)
            hist[i] = (tok, pos, ptr)
            hist.pop(i - MAX_PTRS, None)   # artık hiçbir pencereye girmeyecek
            res.append((self._to_frame(hi, frames[i].shape), _sigmoid(score)))
            self.timing["rest"].append((time.perf_counter() - t) * 1000)
        return res

    def propagate(self, frames: list[np.ndarray], seed_idx: int, seed_mask: np.ndarray) -> list[tuple[np.ndarray, float]]:
        """frames: bir çekimin BGR kareleri (yalnız benzersizler, sırayla). seed_mask: frames[seed_idx]
        için bool maske (herhangi çözünürlük). Her kare için (kare çözünürlüğünde bool maske,
        sigmoid(nesne skoru)) döner. Tohumdan ileri ve (ters listede) geri yayar."""
        cond, seed_out = self._seed(frames[seed_idx], seed_mask)
        fwd = self._track(frames[seed_idx:], cond, len(frames))
        bwd = self._track(frames[seed_idx::-1], cond, len(frames))
        return bwd[::-1] + [seed_out] + fwd
