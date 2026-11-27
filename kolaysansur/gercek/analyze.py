"""Gerçek görüntü analizcisi: anime `analyze.Analyzer` ile aynı arayüz ve aynı çıktı biçimi.

segment_ex → kişi maskeleri (RTMDet-Ins) + kafa kutuları (real_head_detection)
classify   → kare: rating (Freepik) + sahne etiketleri (JoyTag)
             kişi: JoyTag etiketleri (beyaz zemine kırpım, anime ile aynı) + NudeNet bölgeleri + yüz kimliği
             (ArcFace) + yüz görünüyorsa cinsiyet/yaş (genderage) etiketlere işlenir.

Cinsiyet: kurallar 1girl/1boy etiketine bakar (decide.gender). JoyTag fotoğrafta kişiyi çoğu kez doğru
etiketliyor ama yüz görünürken genderage daha güvenilir: yüzde kesin (≥ FACE_SURE) cinsiyet, karşı etiketi
bastırır. Yaş < CHILD_AGE ise 'child' etiketi (rules.CHILD_MIN) — 'kadin' seviyesinde çocuklar ayrılır.
"""
from __future__ import annotations

import cv2
import numpy as np
from PIL import Image

from .. import gpu
from ..analyze import Character, SceneScores, _overlap, _rgb, CROP_MARGIN, TAG_KEEP_THR
from ..analyze import Analyzer as _AnimeAnalyzer
from .detect import NudeNet, Rating, heads as detect_heads
from .face import Faces
from .gender import BodyGender
from .joytag import JoyTag
from .segment import PersonSeg

gpu.install()

FACE_SURE = 0.85       # genderage bu olasılığın üstündeyse cinsiyet kesin sayılır
CHILD_AGE = 13
FACE_IN_HEAD = 0.5     # yüz kutusunun bu kadarı kafa kutusunun içindeyse o kafanın yüzü
# Yüz kutusunun bu kadarı kişinin maskesinde olmalı: kafa kutusu maske örtüşmesiyle atanıyor, yan yana duranlarda
# komşunun kafası (ve yüzü) bu kişiye geçebiliyordu (GoT 2422: Sansa'nın sırtına Arya'nın yüzü → kimlik/çocuk Arya'nın)
FACE_IN_MASK = 0.4


def _inside(a, b) -> float:
    """a kutusunun ne kadarı b kutusunun içinde."""
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    return inter / max((a[2] - a[0]) * (a[3] - a[1]), 1e-6)


class GercekAnalyzer:
    character_crop = _AnimeAnalyzer.character_crop

    @property
    def backend(self):
        # Tek örnek: mod.backend() her çağrıda yeni nesne veriyor; analiz döngüsü her yanlış kesme denetiminde
        # yeni arka uç alıp yüz modellerini yeniden yüklüyordu (The Boys 1080p'de GPU doldu, cublasCreate düştü)
        if "_backend" not in self.__dict__:
            from ..mod import backend
            self.__dict__["_backend"] = backend("gercek")
        return self.__dict__["_backend"]

    def __init__(self):
        self.seg = PersonSeg()
        self.tagger = JoyTag()
        self.nude = NudeNet()
        self.rating = Rating()
        self.faces = Faces()
        # Arka uç (yanlış kesme denetimi, kimlik) kendi Faces'ını tembel yüklüyordu: üç yüz modeli ikinci kez,
        # bellek dolduktan sonra → The Boys'ta cublasCreate düştü (2026-11-27). Aynı oturumlar paylaşılır.
        self.backend.__dict__["_faces"] = self.faces
        self.body_gender = BodyGender()
        self.last_heads: list = []

    # ------------------------------------------------------------------ ucuz
    def segment(self, img_bgr: np.ndarray) -> list[Character]:
        return self.segment_ex(img_bgr)[0]

    def segment_ex(self, img_bgr: np.ndarray):
        inst, weak = self.seg.detect(img_bgr)
        chars = [Character(box=list(map(float, i.box)), score=i.score, mask=i.mask) for i in inst]
        self.last_heads = []
        if not chars and not len(weak.scores):
            return chars, weak
        self.last_heads = detect_heads(_rgb(img_bgr))
        for hb in self.last_heads:
            best, best_ov = None, 0.2
            for ch in chars:
                ov = _overlap(hb, ch.mask)
                if ov > best_ov:
                    best, best_ov = ch, ov
            if best is not None:
                best.heads.append(hb)
        return chars, weak

    # ------------------------------------------------------------------ pahalı
    def tag(self, img: Image.Image) -> dict[str, float]:
        return self.tagger([img], keep=TAG_KEEP_THR)[0]

    def classify(self, img_bgr: np.ndarray, chars: list[Character], want_ccip: list[bool] | None = None) -> SceneScores:
        pil = _rgb(img_bgr)
        crops = [self.character_crop(img_bgr, ch) for ch in chars]
        tags = self.tagger([pil] + crops, keep=TAG_KEEP_THR)
        scene = SceneScores(rating=self.rating(pil), tags=tags[0])
        if not chars:
            return scene
        regions = self.nude(img_bgr)
        body_g = self.body_gender(img_bgr, [ch.box for ch in chars])   # bedenden kadın skoru (gender.py)
        faces = self.faces.detect(img_bgr) if any(ch.heads for ch in chars) else []
        for k, ch in enumerate(chars):
            ch.tags = dict(tags[k + 1])
            ch.booru = [{kk: v for kk, v in b.items() if kk != "nn"} for b in regions if _overlap(b["box"], ch.mask) > 0.3]
            ch.tags.update(body_g[k])
            # Kişinin yüzü: kafalarından birinin içinde kalan en büyük yüz
            mine = [f for f in faces if any(_inside(f[0], hb) >= FACE_IN_HEAD for hb in ch.heads)
                    and _overlap(f[0], ch.mask) >= FACE_IN_MASK]
            ch.ccip = None
            if mine:
                box, _, kps = max(mine, key=lambda f: (f[0][2] - f[0][0]) * (f[0][3] - f[0][1]))
                male, age = self.faces.gender_age(img_bgr, box)
                if male >= FACE_SURE:
                    ch.tags["1boy"] = max(ch.tags.get("1boy", 0), round(male, 4))
                    ch.tags["1girl"] = min(ch.tags.get("1girl", 0), round(1 - male, 4))
                elif male <= 1 - FACE_SURE:
                    ch.tags["1girl"] = max(ch.tags.get("1girl", 0), round(1 - male, 4))
                    ch.tags["1boy"] = min(ch.tags.get("1boy", 0), round(male, 4))
                ch.tags["yas"] = round(age, 1)      # bilgi amaçlı (karar vermez)
                if age < CHILD_AGE:
                    ch.tags["child"] = max(ch.tags.get("child", 0), 0.9)
                want = want_ccip is None or want_ccip[k]
                if want:
                    ch.ccip = self.faces.embed(img_bgr, kps)
        return scene

    def __call__(self, img_bgr: np.ndarray):
        chars = self.segment(img_bgr)
        return self.classify(img_bgr, chars), chars
