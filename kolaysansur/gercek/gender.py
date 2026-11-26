"""Bedenden cinsiyet: SigLIP2-so400m sıfır atış (kişi kırpımı → kadın skoru).

Yüz görünmeyen kişide (arkadan, yandan, kısmi) JoyTag'in 1girl/1boy'u güvenilmez: Mentalist klibinde
gözle etiketlenmiş yüzsüz kırpımlarda (254 kadın, 373 erkek) JoyTag kuralı kadınların %15'ini kaçırıp
erkeklerin yalnız %49'unu tanıyordu. SigLIP2-so400m, eşik 0'da: kadın kaçırma %0, erkek doğru %88; iz
düzeyinde erkek izlerinin tamamı doğru (2026-11-26 ölçümü; yaya nitelik modelleri PETA BEiT / Awiros ve
CLIP L/14 daha kötüydü). Zor olan: uzun saçlı erkek → kadın (güvenli yönde hata).

skor = cos(görüntü, kadın cümleleri ort.) − cos(görüntü, erkek cümleleri ort.); ≥ 0 → kadın. Ölçek ~0.09.
Metin gömmeleri önceden hesaplandı (siglip2_cinsiyet_metin.npz, 6 cümle/sınıf: 'a photo of a woman seen from
behind' ...); çalışma anında metin modeli gerekmez.
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from .models import fetch

CROP_MARGIN = 0.08
KADIN_ESIK = -0.0009   # ham skor; ölçümdeki "eşik 0" (yüzlü kümede iki sınıf medyanının ortası)
TEXT = Path(__file__).with_name("siglip2_cinsiyet_metin.npz")
# Kafası hiç görülmeyen iz için (gercek/prep.py): aynı görüntü gömmesinden iki skor daha.
# kisi: max(kişi cümleleri) − max(kişi-değil: el, nesne, bulanık arka plan, ağaç, kâğıt, kamera, camda yansıma,
# duvar, kol). Mentalist'te 422 kafasız izde eller/kamera/çiçek −0.01'in altında, kişiler üstünde.
# sirt: arkadan kadın cümleleri (uzun saç, at kuyruğu, kadın sırtı/omzu) − erkek (kısa saç, erkek sırtı, ceket).
# Genel kadın skoru yalnız saç görünen kırpımda yanılıyor (arkadan uzun sarı saç −0.016); sirt bunu düzeltiyor.
TEXT2 = Path(__file__).with_name("siglip2_kisi_sirt_metin.npz")


def crop_box(box, w: int, h: int, margin: float = CROP_MARGIN):
    x1, y1, x2, y2 = box
    mx, my = (x2 - x1) * margin, (y2 - y1) * margin
    return (int(max(0, x1 - mx)), int(max(0, y1 - my)), int(min(w, x2 + mx)), int(min(h, y2 + my)))


class BodyGender:
    def __init__(self):
        import onnxruntime as ort
        from .. import gpu
        provs = [("CUDAExecutionProvider", {"cudnn_conv_algo_search": "HEURISTIC"}), "CPUExecutionProvider"]
        provs = [p for p in provs if (p[0] if isinstance(p, tuple) else p) in ort.get_available_providers()]
        self.sess = ort.InferenceSession(str(fetch("siglip2_vision")), providers=provs)
        t = np.load(TEXT)
        self.w = (t["woman"] - t["man"]).astype(np.float32)
        t2 = np.load(TEXT2)
        self.person, self.nonperson = t2["person"], t2["nonperson"]
        self.w_sirt = (t2["sirt_woman"] - t2["sirt_man"]).astype(np.float32)

    @staticmethod
    def _prep(crop_bgr: np.ndarray) -> np.ndarray:
        # Ölçümdeki gibi: RGB, oranı korumadan 224×224 BICUBIC, (x/255 − 0.5)/0.5
        from PIL import Image
        im = Image.fromarray(cv2.cvtColor(crop_bgr, cv2.COLOR_BGR2RGB)).resize((224, 224), Image.BICUBIC)
        x = np.asarray(im, np.float32) / 255.0
        return ((x - 0.5) / 0.5).transpose(2, 0, 1)

    def scores(self, crops_bgr: list[np.ndarray], batch: int = 16) -> list[dict]:
        """Kırpım başına {'kadin_skor', 'kisi_skor', 'sirt_skor'}."""
        out = []
        for i in range(0, len(crops_bgr), batch):
            x = np.stack([self._prep(c) for c in crops_bgr[i:i + batch]])
            e = self.sess.run(["pooler_output"], {"pixel_values": x})[0].astype(np.float32)
            e /= np.linalg.norm(e, axis=1, keepdims=True) + 1e-9
            kisi = (e @ self.person.T).max(1) - (e @ self.nonperson.T).max(1)
            out += [{"kadin_skor": round(float(a), 4), "kisi_skor": round(float(b), 4), "sirt_skor": round(float(c), 4)}
                    for a, b, c in zip(e @ self.w, kisi, e @ self.w_sirt)]
        return out

    def __call__(self, img_bgr: np.ndarray, boxes) -> list[dict]:
        h, w = img_bgr.shape[:2]
        crops = []
        for b in boxes:
            x1, y1, x2, y2 = crop_box(b, w, h)
            crops.append(img_bgr[y1:max(y2, y1 + 2), x1:max(x2, x1 + 2)])
        return self.scores(crops) if crops else []
