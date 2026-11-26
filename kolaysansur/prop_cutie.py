"""Maske yayılımı (video object segmentation): Cutie small, resmi ONNX dönüşümü (prototip).

Kaynak: HF `hkchengrex/Cutie-onnx` (MIT; cutie-small-mega.pth, ResNet-18). Ağ beş grafa bölünmüş:
image_encoder, mask_encoder, pixel_readout (top-30 eşleme), object_transformer, decoder.

- Grafların ağırlıkları dış veri (`<graf>.data`) olarak bekleniyor ama repoda yok; `weights.bin` +
  `manifest.json`'dan yeniden kuruluyor: büyük tensörler kanal başına simetrik int8 + fp32 ölçek,
  gerisi ham bayt (export/package.py'nin tersi).
- Kare döngüsü, piksel belleği ve nesne belleği graflarda değil; export/loop.py'den (tarayıcıdaki
  model.js ile aynı döngü, inference_core.py + memory_manager.py'nin tek nesnelik hâli) taşındı.
  Ayarlar eval_config'teki gibi: 5 karede bir belleğe yaz, en çok 5 bellek karesi (ilki kalıcı),
  top-30, uzun süreli bellek yok.
- Görüntü RGB/255 verilir; mean/std normalizasyonu grafın içinde.
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
from huggingface_hub import hf_hub_download

REPO = "hkchengrex/Cutie-onnx"
GRAPHS = ("image_encoder", "mask_encoder", "pixel_readout", "object_transformer", "decoder")
DEFAULT_DIR = Path(__file__).resolve().parent.parent / "models" / "cutie_onnx"

MEM_EVERY = 5        # eval_config.mem_every
MAX_MEM_FRAMES = 5   # eval_config.max_mem_frames (ilk kare kalıcı + 4 kayan)


def _build_model_dir(model_dir: Path) -> None:
    """HF'den grafları indirip her grafın dış veri dosyasını weights.bin'den yeniden kurar."""
    model_dir.mkdir(parents=True, exist_ok=True)
    if all((model_dir / f"{g}.onnx").exists() and (model_dir / f"{g}.data").exists() for g in GRAPHS):
        return
    manifest = json.loads(Path(hf_hub_download(REPO, "manifest.json")).read_text())
    blob = np.fromfile(hf_hub_download(REPO, manifest["blob"]), np.uint8)
    for g in GRAPHS:
        info = manifest["graphs"][g]
        data = np.zeros(info["dataBytes"], np.uint8)
        for t in info["tensors"]:
            off, src = t["off"], t["src"]
            if t["q"] == "raw":
                data[off:off + t["bytes"]] = blob[src:src + t["bytes"]]
                continue
            # int8 kanal başına simetrik: w[satır] = q[satır] * ölçek[satır]
            assert t["q"] == "int8" and t["to"] == "f32", t
            n, rows = t["n"], t["rows"]
            scales = blob[t["scales"]:t["scales"] + 4 * rows].view("<f4")
            q = blob[src:src + n].view(np.int8).reshape(rows, -1).astype(np.float32)
            w = (q * scales[:, None]).astype("<f4").reshape(-1)
            data[off:off + 4 * n] = w.view(np.uint8)
        # ORT dış veriyi .onnx'in yanındaki dataPath'ten okur
        (model_dir / info["dataPath"]).write_bytes(data.tobytes())
        (model_dir / info["onnx"]).write_bytes(Path(hf_hub_download(REPO, info["onnx"])).read_bytes())


def _pos_enc(h: int, w: int, scale: float = 32.0, eps: float = 1e-6) -> np.ndarray:
    """PositionalEncoding: (h, w, 256), önce x yarısı sonra y yarısı."""
    d = 128
    inv_freq = (1.0 / (128 ** (np.arange(0, d, 2, dtype=np.float32) / d))).astype(np.float32)

    def emb(n):
        pos = np.arange(n, dtype=np.float32)
        pos = (pos / np.float32(pos[-1] + eps) * np.float32(scale)).astype(np.float32)
        s = (pos[:, None] * inv_freq[None]).astype(np.float32)
        return np.stack([np.sin(s), np.cos(s)], -1).reshape(n, -1)

    out = np.zeros((h, w, 2 * d), np.float32)
    out[:, :, :d] = emb(w)[None]
    out[:, :, d:] = emb(h)[:, None]
    return out


def _segment_tail(logits: np.ndarray) -> np.ndarray:
    """CUTIE.segment'in decoder sonrası: aggregate, x4 bilineer, softmax → ön plan olasılığı."""
    p = 1.0 / (1.0 + np.exp(-logits[0, 0].astype(np.float32)))
    two = np.clip(np.stack([1.0 - p, p]), 1e-7, 1 - 1e-7)
    lg = np.log(two / (1 - two))
    h, w = lg.shape[1:]
    # F.interpolate(bilinear, align_corners=False) = cv2 INTER_LINEAR (yarım piksel merkezli)
    up = np.stack([cv2.resize(c, (w * 4, h * 4), interpolation=cv2.INTER_LINEAR) for c in lg])
    # iki kanallı softmax'in ön plan kanalı = sigmoid(l1 - l0)
    return (1.0 / (1.0 + np.exp(up[0] - up[1]))).astype(np.float32)


def _pool16(m: np.ndarray, h: int, w: int) -> np.ndarray:
    return m.reshape(h, 16, w, 16).mean((1, 3))


class CutiePropagator:
    def __init__(self, model_dir: str | Path | None = None, size: int = 480):
        model_dir = Path(model_dir) if model_dir is not None else DEFAULT_DIR
        _build_model_dir(model_dir)
        opts = ort.SessionOptions()
        opts.log_severity_level = 3
        avail = ort.get_available_providers()
        providers = [p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in avail]
        self.s = {g: ort.InferenceSession(str(model_dir / f"{g}.onnx"), opts, providers=providers) for g in GRAPHS}
        self.size = size

    def _run(self, name: str, feeds: dict) -> list:
        return self.s[name].run(None, {k: np.ascontiguousarray(v, dtype=np.float32) for k, v in feeds.items()})

    def _track(self, frames: list[np.ndarray], mask: np.ndarray) -> list[np.ndarray]:
        """frames[0] maskeli; her kare için işlem çözünürlüğünde ön plan olasılığı (loop.run)."""
        H0, W0 = mask.shape
        H, W = H0 + (-H0) % 16, W0 + (-W0) % 16
        lh, lw = (H - H0) // 2, (W - W0) // 2      # pad_divide_by: ortalanmış dolgu
        h, w = H // 16, W // 16
        pe = _pos_enc(h, w)
        sensory = np.zeros((1, 1, 256, h, w), np.float32)
        perm, fifo = None, []                      # bellek girdisi: (key, shrinkage, value, mask)
        obj_mem = None                             # nesne belleği: toplamlar + alan (fp64)
        last_mask, last_mem_ti = None, 0
        probs = []
        for ti, fr in enumerate(frames):
            image = np.zeros((1, 3, H, W), np.float32)
            image[0, :, lh:lh + H0, lw:lw + W0] = fr.transpose(2, 0, 1) / 255.0
            pix_feat, key, shrinkage, selection, f8, f4 = self._run("image_encoder", {"image": image})
            is_mem = ti == 0 or ti - last_mem_ti >= MEM_EVERY
            if ti == 0:
                m = np.zeros((H, W), np.float32)
                m[lh:lh + H0, lw:lw + W0] = mask
                # step(): sert maskenin aggregate + softmax'i
                p = np.clip(np.stack([1 - m, m]), 1e-7, 1 - 1e-7)
                lg = np.log(p / (1 - p))
                e = np.exp(lg - lg.max(0))
                prob = (e[1] / e.sum(0)).astype(np.float32)
            else:
                ks = [perm] + fifo
                visual, _match = self._run("pixel_readout", {
                    "mem_key": np.concatenate([k[0] for k in ks], 1),
                    "mem_shrinkage": np.concatenate([k[1] for k in ks], 1),
                    "mem_value": np.concatenate([k[2] for k in ks], 0),
                    "mem_mask": np.concatenate([k[3] for k in ks], 0),
                    "key": key, "selection": selection})
                # QueryTransformer: obj_values = obj_sums / (obj_area + 1e-4)
                obj_values = obj_mem[:, :-1] / (obj_mem[:, -1:] + 1e-4)
                r3, _aux, _qw, _pw = self._run("object_transformer", {
                    "visual": visual, "pix_feat": pix_feat, "sensory": sensory,
                    "last_mask": _pool16(last_mask, h, w)[None, None], "obj_values": obj_values, "pe": pe})
                sensory, logits = self._run("decoder", {"f8": f8, "f4": f4, "readout": r3, "sensory": sensory})
                prob = _segment_tail(logits)
            last_mask = prob
            if is_mem:
                value, sensory, summ = self._run("mask_encoder", {
                    "image": image, "pix_feat": pix_feat, "sensory": sensory, "mask": prob[None, None], "pe": pe})
                entry = (key[0].reshape(64, -1), shrinkage[0].reshape(1, -1), value,
                         _pool16(prob, h, w).reshape(-1, 1))
                if perm is None:
                    perm = entry
                else:
                    fifo = (fifo + [entry])[-(MAX_MEM_FRAMES - 1):]
                # add_memory: özetlerin yürüyen toplamı; graf ortalama + alan veriyor
                area = summ[0, 0, :, -1:].astype(np.float64)
                add = np.concatenate([summ[0, 0, :, :-1] * (area + 1e-4), area], 1)
                obj_mem = add if obj_mem is None else obj_mem + add
                last_mem_ti = ti
            # uint8: uzun çekimde float32 olasılıklar GB'larca tutuyordu (GoT 6672 karelik çekim, 2026-11-26)
            probs.append(np.round(prob[lh:lh + H0, lw:lw + W0] * 255).astype(np.uint8))
        return probs

    def propagate(self, frames: list[np.ndarray], seed_idx: int, seed_mask: np.ndarray) -> list[tuple[np.ndarray, float]]:
        """frames: bir sahnenin BGR kareleri (yalnız tekil kareler, sırayla). seed_mask: frames[seed_idx]
        için bool maske (herhangi çözünürlük). Her kare için (kare çözünürlüğünde bool maske, güven =
        maske içindeki ortalama olasılık) döner. Tohumdan ileri ve geri (ters listede) yayılır."""
        fh, fw = frames[0].shape[:2]
        sc = self.size / min(fh, fw)
        ph, pw = round(fh * sc), round(fw * sc)
        n = len(frames)

        def small(order):
            # Kare kare dönüştürülür: tüm sahnenin kopyası (uzun çekimde ~8 GB) tutulmaz. frames tembel
            # dizi olabilir (stabilize: JPEG'den açılan kareler).
            for i in order:
                yield cv2.cvtColor(cv2.resize(frames[i], (pw, ph), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB)

        seed = cv2.resize(seed_mask.astype(np.float32), (pw, ph), interpolation=cv2.INTER_AREA) > 0.5

        probs: list[np.ndarray | None] = [None] * n
        probs[seed_idx:] = self._track(small(range(seed_idx, n)), seed)
        if seed_idx > 0:
            bwd = self._track(small(range(seed_idx, -1, -1)), seed)
            for i, p in enumerate(bwd[1:], 1):
                probs[seed_idx - i] = p
            del bwd

        def gen():
            for k in range(n):
                p, probs[k] = probs[k], None
                big = cv2.resize(p, (fw, fh), interpolation=cv2.INTER_LINEAR)
                m = big > 127
                yield m, (float(big[m].mean()) / 255.0 if m.any() else 0.0)
        return gen()
