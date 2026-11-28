"""Çıplaklık / cinsel içerik özellik taraması: videodan her ADIM sn'de bir kare, kare başına
  - NudeNet 640m: 18 sınıfın en yüksek güveni + o kutunun kare alanı oranı,
  - Freepik NSFW (EVA02, 4 sınıf: neutral/low/medium/high) olasılıkları,
  - SigLIP2-so400m görüntü gömmesi (birim, fp16): istem/sonda denemeleri GPU'suz yapılabilsin.
Çıktı WORK/tara.npz. Kural/sonda iterasyonu bu önbellek üzerinde (research/gercek/GECE_PLANI.md).

  python tools/gercek_tara.py out/gercek/got_s01e01            # analysis.json'daki kaynak
  python tools/gercek_tara.py out/gercek/theboys --src VIDEO   # analizsiz
"""
import argparse, json, os, sys, time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kolaysansur.gercek.models import fetch  # noqa: E402

NN_CLASSES = ["FEMALE_GENITALIA_COVERED", "FACE_FEMALE", "BUTTOCKS_EXPOSED", "FEMALE_BREAST_EXPOSED",
              "FEMALE_GENITALIA_EXPOSED", "MALE_BREAST_EXPOSED", "ANUS_EXPOSED", "FEET_EXPOSED", "BELLY_COVERED",
              "FEET_COVERED", "ARMPITS_COVERED", "ARMPITS_EXPOSED", "FACE_MALE", "BELLY_EXPOSED",
              "MALE_GENITALIA_EXPOSED", "ANUS_COVERED", "FEMALE_BREAST_COVERED", "BUTTOCKS_COVERED"]
CLIP_MEAN = np.array([0.48145466, 0.4578275, 0.40821073], np.float32)
CLIP_STD = np.array([0.26862954, 0.26130258, 0.27577711], np.float32)


def sess(path):
    import onnxruntime as ort
    cuda = {"cudnn_conv_algo_search": "HEURISTIC", "arena_extend_strategy": "kSameAsRequested"}
    # ks-gpu'nun KS_GPU_ARENA_MB tavanı burada da (2026-11-28: tara 6.3 GB aldı, masaüstüne 970 MB kaldı)
    if os.environ.get("KS_GPU_ARENA_MB"):
        cuda["gpu_mem_limit"] = str(int(float(os.environ["KS_GPU_ARENA_MB"]) * 1024 * 1024))
    provs = [("CUDAExecutionProvider", cuda), "CPUExecutionProvider"]
    return ort.InferenceSession(str(path), providers=provs)


def nudenet_in(img):
    h, w = img.shape[:2]
    s = 640 / max(h, w)
    r = cv2.resize(img, (int(round(w * s)), int(round(h * s))))
    pad = np.zeros((640, 640, 3), np.uint8)
    pad[:r.shape[0], :r.shape[1]] = r
    return (cv2.cvtColor(pad, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0).transpose(2, 0, 1), s


def nudenet_out(o, s, h, w):
    """o: (22, N) → (18 max güven, 18 kutu alan oranı)."""
    cls = o[4:]                                   # (18, N)
    best = cls.argmax(1)
    conf = cls.max(1)
    bw, bh = o[2, best] / s, o[3, best] / s
    area = np.clip(bw * bh / (w * h), 0, 1)
    return conf.astype(np.float16), area.astype(np.float16)


def clip_in(img, size, mean, std):
    r = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), (size, size), interpolation=cv2.INTER_CUBIC)
    return ((r.astype(np.float32) / 255.0 - mean) / std).transpose(2, 0, 1)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("work")
    p.add_argument("--src")
    p.add_argument("--step", type=float, default=0.5)
    p.add_argument("--batch", type=int, default=8)
    a = p.parse_args()
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    src = a.src or json.loads((work / "analysis.json").read_text())["source"]
    cap = cv2.VideoCapture(src)
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    want = sorted({int(round(k * a.step * fps)) for k in range(int(n / fps / a.step) + 1)} - {n})
    nn, fp, sg = sess(fetch("nudenet")), sess(fetch("freepik")), sess(fetch("siglip2_vision"))
    T, NC, NA, FP, EMB = [], [], [], [], []
    buf = []
    t0 = time.time()

    def flush():
        if not buf:
            return
        imgs = [b[1] for b in buf]
        h, w = imgs[0].shape[:2]
        x, ss = zip(*[nudenet_in(i) for i in imgs])
        o = nn.run(None, {"images": np.stack(x)})[0]
        for k in range(len(imgs)):
            c, ar = nudenet_out(o[k], ss[k], h, w)
            NC.append(c)
            NA.append(ar)
        lg = fp.run(None, {"pixel_values": np.stack([clip_in(i, 448, CLIP_MEAN, CLIP_STD) for i in imgs])})[0]
        e = np.exp(lg - lg.max(1, keepdims=True))
        FP.extend((e / e.sum(1, keepdims=True)).astype(np.float16))
        half = np.array([0.5] * 3, np.float32)
        em = sg.run(["pooler_output"], {"pixel_values": np.stack([clip_in(i, 224, half, half) for i in imgs])})[0]
        em = em.astype(np.float32)
        em /= np.linalg.norm(em, axis=1, keepdims=True) + 1e-9
        EMB.extend(em.astype(np.float16))
        T.extend(b[0] for b in buf)
        buf.clear()

    wi, fi = 0, 0
    while wi < len(want) and cap.grab():
        if fi == want[wi]:
            _, img = cap.retrieve()
            buf.append((fi, img))
            wi += 1
            if len(buf) >= a.batch:
                flush()
                if wi % 400 < a.batch:
                    el = time.time() - t0
                    print(f"\r  {wi}/{len(want)} kare  {el:.0f} sn", end="", file=sys.stderr, flush=True)
        fi += 1
    flush()
    np.savez_compressed(work / "tara.npz", frame=np.array(T), fps=fps, step=a.step, nn_conf=np.stack(NC),
                        nn_area=np.stack(NA), freepik=np.stack(FP), emb=np.stack(EMB), nn_classes=np.array(NN_CLASSES))
    print(f"\n{len(T)} kare, {time.time() - t0:.0f} sn")


if __name__ == "__main__":
    main()
