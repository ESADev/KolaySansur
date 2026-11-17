"""Her ONNX modeli farklı execution provider ayarlarıyla ölçer ve çıktı sapmasını raporlar.
Analizde gerçekten çalışan girdiler yakalanır (birkaç kare), sonra her model ayrı ayrı denenir.
Kullanım: python tools/ep_bench.py <klip> [config,...]"""
import sys, time, os
import numpy as np, cv2, onnxruntime as ort
ort.preload_dlls()
import ctypes, tensorrt_libs
for _f in ("libnvinfer.so.10", "libnvinfer_plugin.so.10", "libnvonnxparser.so.10"):
    ctypes.CDLL(os.path.join(os.path.dirname(tensorrt_libs.__file__), _f), mode=ctypes.RTLD_GLOBAL)

CAP = {}   # model yolu -> [(feed dict)]
_IS = ort.InferenceSession
class Rec(_IS):
    def __init__(self, path, *a, **k):
        super().__init__(path, *a, **k); self._p = path
    def run(self, names, feed, *a, **k):
        lst = CAP.setdefault(self._p, [])
        if len(lst) < 6:
            lst.append({n: np.array(v) for n, v in feed.items()})
        return super().run(names, feed, *a, **k)
ort.InferenceSession = Rec

from kolaysansur import analyze
an = analyze.Analyzer()
cap = cv2.VideoCapture(sys.argv[1])
import gc
for i in range(400):
    ok, img = cap.read()
    if not ok: break
    if i % 40 == 0:
        ch = an.segment(img); an.classify(img, ch, [True] * len(ch))
ort.InferenceSession = _IS

CACHE = os.path.expanduser("~/.cache/kolaysansur/trt")
os.makedirs(CACHE, exist_ok=True)
CONF = {
    "cuda": ["CUDAExecutionProvider"],
    "cuda_exh": [("CUDAExecutionProvider", {"cudnn_conv_algo_search": "EXHAUSTIVE"})],
    "trt32": [("TensorrtExecutionProvider", {"trt_engine_cache_enable": True, "trt_engine_cache_path": CACHE,
                                             "trt_timing_cache_enable": True, "trt_timing_cache_path": CACHE}), "CUDAExecutionProvider"],
    "trt16": [("TensorrtExecutionProvider", {"trt_fp16_enable": True, "trt_engine_cache_enable": True, "trt_engine_cache_path": CACHE,
                                             "trt_timing_cache_enable": True, "trt_timing_cache_path": CACHE}), "CUDAExecutionProvider"],
}
want = sys.argv[2].split(",") if len(sys.argv) > 2 else list(CONF)
flt = sys.argv[3] if len(sys.argv) > 3 else ""
opts = ort.SessionOptions(); opts.log_severity_level = 3
for path, feeds in CAP.items():
    if flt not in path:
        continue
    shapes = sorted({tuple(v.shape) for f in feeds for v in f.values()})
    print(f"\n{os.path.basename(path)}  girdiler {shapes[:4]}{' ...' if len(shapes) > 4 else ''}", flush=True)
    base = None
    for c in want:
        try:
            t = time.time(); s = ort.InferenceSession(path, opts, providers=CONF[c]); s.run(None, feeds[0]); build = time.time() - t
            outs = [s.run(None, f) for f in feeds]
            n = 0; t = time.perf_counter()
            while time.perf_counter() - t < 3:
                s.run(None, feeds[n % len(feeds)]); n += 1
            ms = 1000 * (time.perf_counter() - t) / n
            if base is None:
                base, dev = outs, 0.0
            else:
                dev = max(float(np.abs(a.astype(np.float32) - b.astype(np.float32)).max() / (np.abs(b).max() + 1e-9))
                          for o, ob in zip(outs, base) for a, b in zip(o, ob) if a.shape == b.shape)
            print(f"  {c:9} {ms:7.1f} ms   kurulum {build:5.1f} sn   bağıl en büyük sapma {dev:.2e}", flush=True)
            del s
        except Exception as e:
            print(f"  {c:9} HATA {str(e)[:150]}", flush=True)
