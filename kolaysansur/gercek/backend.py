"""Gerçek mod arka ucu (kolaysansur/mod.py): kimlik ArcFace, render sırasında yüz SCRFD, kafa real_head."""
from __future__ import annotations

from functools import cached_property

import cv2
import numpy as np


class GercekBackend:
    name = "gercek"
    # ArcFace kosinüs farkı (1 - benzerlik). Aynı kişi tipik olarak < 0.6, farklı kişi > 0.75
    # (insightface buffalo_l doğrulama eşiği benzerlik ~0.3-0.4). Kimlik yayması yanlış eşleşmede pahalı:
    # temkinli eşik.
    SAME = 0.6
    FALSE_CUT = 0.5
    SCENE_MIN_HITS = 2  # sahne sebebi (rating, öpüşme...) en az bu kadar örnekte görülmeli (video.py)
    SPLIT_SAME = 0.45   # iz bölme: iki parçanın yüzü bu kadar yakınsa aynı kişi (CCIP'te 0.12)
    # Siluet bozma (render.soften) normal kat sayısı; anime 0.6. Kullanıcı Mentalist odakta 0.6 ile 0.3'ü
    # karşılaştırıp 0.3'ü seçti (2026-11-26). Dar giyimli, silueti belirgin bir karakterde yeniden denetlenecek.
    SOFT_BASE = 0.3
    # Göğüs/kalça belirgin kişi: anime SOFT_FOCUS 1.5 (taban 0.6'nın 2.5 katı) gerçek modda tabanın 5 katıydı,
    # kadın balonun içinde yürüyor gibi görünüyordu (#21 About Time 9 sn, kullanıcı 30 Kas sabah). Tabanın 2 katı.
    SOFT_FOCUS = 0.6

    def analyzer(self):
        from .analyze import GercekAnalyzer
        return GercekAnalyzer()

    @cached_property
    def _faces(self):
        from .face import Faces
        return Faces()

    # ---- kimlik: kişi kırpımında yüz bulunur, hizalanır, ArcFace
    def identity(self, crop) -> np.ndarray | None:
        img = cv2.cvtColor(np.asarray(crop.convert("RGB")), cv2.COLOR_RGB2BGR)
        fs = self._faces.detect(img)
        if not fs:
            return None
        box, _, kps = max(fs, key=lambda f: (f[0][2] - f[0][0]) * (f[0][3] - f[0][1]))
        return self._faces.embed(img, kps)

    def identity_diff(self, a, b) -> float:
        from .face import identity_diff
        return identity_diff(a, b)

    def identity_batch(self, feats) -> np.ndarray:
        f = np.stack([np.asarray(x, np.float32) for x in feats])
        f /= np.linalg.norm(f, axis=1, keepdims=True) + 1e-9
        return 1.0 - f @ f.T

    def identity_threshold(self) -> float:
        return self.SAME

    # ---- render
    def heads(self, pil) -> list[list[float]]:
        from .detect import heads
        return heads(pil)

    @cached_property
    def _parser(self):
        from .faceparse import FaceParser
        return FaceParser()

    def face_masks(self, img_bgr) -> list[tuple[list[float], np.ndarray]]:
        """Tesettür seviyesi: [(yüz kutusu, kare boyu bool yüz maskesi)] — saç/kulak/boyun hariç piksel yüz."""
        fs = self._faces.detect(img_bgr)
        self.son_sac = []
        self.son_tespit = [list(map(float, f[0])) for f in fs]   # ham yüz kutuları (video.sahipsiz_at)
        self.son_kps = [np.asarray(f[2], np.float32) for f in fs]  # 5 anahtar nokta, face_masks sırasıyla (video yüz çekirdeği)
        if not fs:
            return []
        ms = self._parser.masks(img_bgr, [f[0] for f in fs], [f[2] for f in fs], [float(f[1]) for f in fs])
        self.son_sac = list(getattr(self._parser, "son_sac", []))
        return [(list(map(float, f[0])), m) for f, m in zip(fs, ms)]

    def faces(self, pil) -> list[list[float]]:
        img = cv2.cvtColor(np.asarray(pil.convert("RGB")), cv2.COLOR_RGB2BGR)
        return [list(map(float, b)) for b, _, _ in self._faces.detect(img)]

# Çekim kesmesi (tools/gercek_kesme.py ve analiz): anime eşiği 28 canlı çekimde aynı paletli karşılıklı çekimleri
# kaçırıyordu (GoT Ned ↔ Catelyn 24.5-26.4). Fark ≥ CUT_MIN ve önceki CUT_WIN karenin ortancasının CUT_RATIO katı.
CUT_MIN, CUT_RATIO, CUT_WIN = 10.0, 6.0, 6
GercekBackend.CUT_MIN, GercekBackend.CUT_RATIO, GercekBackend.CUT_WIN = CUT_MIN, CUT_RATIO, CUT_WIN
# Çekim sınırı TransNetV2 ile (gercek/transnet.py; kare farkı kuralı yalnız eski analizlerde / yedek). 2026-11-27.
GercekBackend.TRANSNET = True
# Analizden sonra çekim başına Qwen3-VL-2B öpüşme/iç çamaşırı puanı (gercek/vlm.py → WORK/vlm.json, CPU).
# video.decide VLM_OPUS ile okur. 2026-11-27: GoT kaçan 19→10, Princess Bride tüm görsel öpüşmeler.
GercekBackend.VLM = True
