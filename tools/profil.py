"""Analiz profili: analyze_video'yu kısa bir klipte çalıştırıp her aşamanın süresini iş parçacığına göre toplar.
Kullanım: python tools/profil.py <klip> <iş dizini>"""
import sys, time, threading, functools, collections
import cv2
from kolaysansur import video, analyze, instances

T = collections.defaultdict(float); N = collections.Counter()
lock = threading.Lock()

def timed(name, fn):
    @functools.wraps(fn)
    def w(*a, **k):
        t = time.perf_counter()
        try:
            return fn(*a, **k)
        finally:
            key = (threading.current_thread().name.split("-")[0], name)
            with lock:
                T[key] += time.perf_counter() - t; N[key] += 1
    return w

class Sess:
    def __init__(self, s, name): self.s, self.name = s, name
    def run(self, *a, **k): return timed(self.name, self.s.run)(*a, **k)
    def __getattr__(self, x): return getattr(self.s, x)

class Cap(cv2.VideoCapture):
    def read(self, *a): return timed("kare_oku", super().read)(*a)

video.cv2.VideoCapture = Cap
for mod, names in [(analyze, ["detect_heads", "anime_dbrating_score", "get_wd14_tags", "detect_with_booru_yolo", "ccip_extract_feature"]),
                   (video, ["_small", "_false_cut", "_iou", "_box_iou"])]:
    for n in names:
        setattr(mod, n, timed(n, getattr(mod, n)))
for n in ["_preprocess", "_decode", "_masks", "_refine"]:
    setattr(instances.AnimeInsSeg, n, timed(n, getattr(instances.AnimeInsSeg, n)))
instances.AnimeInsSeg._mask_logits = staticmethod(timed("_mask_logits", instances.AnimeInsSeg._mask_logits))
analyze.Analyzer.character_crop = timed("character_crop", analyze.Analyzer.character_crop)
analyze.Analyzer.classify = timed("classify(toplam)", analyze.Analyzer.classify)
analyze.Analyzer.segment_ex = timed("segment_ex(toplam)", analyze.Analyzer.segment_ex)
_imw = cv2.imwrite; video.cv2.imwrite = timed("maske_yaz", _imw)

an = analyze.Analyzer()
an.ins.det = Sess(an.ins.det, "det_onnx"); an.ins.refiner = Sess(an.ins.refiner, "refine_onnx")
# ısınma: modeller ilk çağrıda yüklenir, ölçüme girmesin
cap = cv2.VideoCapture(sys.argv[1]); ok, img = cap.read(); cap.release()
an.classify(img, an.segment(img), [True] * 8)
T.clear(); N.clear()
t0 = time.perf_counter()
a = video.analyze_video(sys.argv[1], sys.argv[2], an)
wall = time.perf_counter() - t0
fr = a["frames"]; u = sum(1 for f in fr if "dup" not in f)
nc = sum(len(f["chars"]) for f in fr if "dup" not in f)
print(f"\nduvar saati {wall:.1f} sn, kare {len(fr)}, benzersiz {u}, karakter {nc}, örnek {len(a['scene_samples'])}  -> {u / wall:.2f} benzersiz kare/sn")
for (th, n), t in sorted(T.items(), key=lambda x: -x[1]):
    print(f"  {th:10} {n:22} {t:7.1f} sn  {N[(th, n)]:6d} çağrı  {1000 * t / max(N[(th, n)], 1):7.1f} ms/çağrı")
