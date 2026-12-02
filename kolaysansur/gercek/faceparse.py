"""Yüz bölütleme: başörtüsü gibi açık kalacak yüz bölgesinin piksel maskesi.

Model: BiSeNet (ResNet18 omurga), CelebAMask-HQ 19 sınıf, 512x512 giriş, yakhyo/face-parsing ONNX
çıktısı (kod MIT; ağırlıklar CelebAMask-HQ ile eğitildi → "non-commercial research", insightface ile aynı).
Ön işleme yakhyo/face-parsing onnx_inference.py ile aynı: RGB, /255, ImageNet ortalama/sapma.

Sınıflar: 0 arka plan, 1 cilt, 2-3 kaş, 4-5 göz, 6 gözlük, 7-8 kulak, 9 küpe, 10 burun, 11 ağız,
12-13 dudak, 14 boyun, 15 kolye, 16 giysi, 17 saç, 18 şapka. Yüz = 1,2,3,4,5,6,10,11,12,13.

Akış: SCRFD kutusu merkezli kare kırpım (kenar = kutu * SCALE), 5 nokta varsa göz çizgisine göre
döndürülür (model dik yüzle eğitildi). Model kırpımın içindeki her yüzü işaretleyebildiği için
yalnız SCRFD kutusuyla örtüşen bileşen alınır, içteki arka plan delikleri (karanlık yüz) doldurulur\n(saç/kulak/boyun sınıfı delikler açılmaz),
yüz boyuna oranlı birkaç piksel genişletilir, sonra kareye geri çizilir.
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

from .. import gpu
from .models import fetch

SIZE = 512


def _argmax_kanal(a: np.ndarray) -> np.ndarray:
    """a.argmax(1) ile birebir (eşitlikte ilk sınıf), uint8. (N, 19, 512, 512) float'ta numpy argmax eksen 1 boyunca
    adımlı okuyor: render'da yüz başına ~4 ms, modelin kendisinin yarısı (BB 2000 kare profil 2 Ara: 21.6 / 38.8 sn).
    Sınıf sınıf ardışık karşılaştırma bitişik bellekte."""
    best = a[:, 0].copy()
    idx = np.zeros(best.shape, np.uint8)
    for c in range(1, a.shape[1]):
        m = a[:, c] > best
        idx[m] = c
        np.maximum(best, a[:, c], out=best)
    return idx
PARSE_BATCH = 4      # tek çağrıdaki en çok yüz (GPU arena sınırı)
SCALE = 1.8         # kırpım kenarı / SCRFD kutusunun uzun kenarı (CelebA-HQ kırpımlarına yakın oran)
FACE_CLASSES = (1, 2, 3, 4, 5, 6, 10, 11, 12, 13)
# delik doldurmada bile açılmayacak sınıflar: kulak, küpe, boyun, kolye, giysi, saç, şapka
NEVER_CLASSES = (7, 8, 9, 14, 15, 16, 17, 18)
CLIP = float(__import__("os").environ.get("KS_FACE_CLIP", "0.12"))         # maske SCRFD kutusunun her yanda bu oranda genişletilmişinin dışına taşmaz (boyun/ense
                     # cilt sanılınca yayılmasın; ölçüm: arkadan profilde maske kutunun 1.3 katına yayılıyordu)
# Yüz elipsi, göz-ağız eksenine göre (göz 0, ağız 1; birim = göz-ağız mesafesi): merkez ELL_C, eksen boyu
# yarıçapı ELL_A, enine yarıçap ELL_B. Alın üstü ~-1.15, çene ucu ~1.7. Eksen boyu kırpma (-1.25..1.85) şakaktaki
# saç tutamını ve çene altındaki boynu açık bırakıyordu (Mentalist 2:41, kullanıcı).
ELL_C, ELL_A, ELL_B = 0.28, 1.42, 1.12
DILATE = -0.0075     # < 0: içe çekme (yüz kutusu uzun kenarının oranı). Genişletme (+0.03) saç/boyun/arka
                     # plan çıkarıldıktan sonra yapıldığı için tam oralara taşıyordu (Mentalist 3:11 profil, kullanıcı
                     # 4 hali karşılaştırıp "içe çekilmiş az" (−0.015) seçti, sonra çekmesiz ile ortası istedi, 2026-11-26)
# Küçük yüz (kutu yüksekliği < SMALL_FACE_PX): ayrıştırma kareden kareye çok oynuyor (Mentalist 0:31 kalabalık,
# 40-60 px yüzler: ardışık IoU çoğu kez < 0.3, ara ara boş; kullanıcı "yüz flicker'lanıyor"). Bu boyutta saç/kulak
# ayrıntısı seçilmiyor: yüz elipsi doğrudan 5 noktadan çizilir (ELL_SMALL ile biraz küçültülmüş).
# Kullanıcı elipsli titreme videosunu (160 px) beğendi ("titreme_B2_Elips videosu çok iyi"). Elips ayrıştırmayı
# beklemediği için ensedeki sahte yüz kutusunda saçı daire olarak açıyordu: elips yalnız ayrıştırma kutunun en az
# ELL_MIN_FILL'i kadar yüz derisi bulduysa çizilir, bulmadıysa yüz açılmaz (video.FACE_MIN_FILL ile aynı oran).
SMALL_FACE_PX = 160
FACE_ELL = float(__import__("os").environ.get("KS_FACE_ELL", "0.7"))  # büyük yüzde eklenen oval ölçeği (0 = kapalı)
ELL_MIN_FILL = 0.15
ELL_SMALL = 0.9
TINY_FACE_PX = 50
TINY_SCORE = 0.65
MEAN = np.array([0.485, 0.456, 0.406], np.float32) * 255
STD = np.array([0.229, 0.224, 0.225], np.float32) * 255


def _main_only(path: Path) -> Path:
    """Yardımcı başlıkları (2 ek 19x512x512 çıktı) atılmış kopya: CPU'da ~%20 hızlı, GPU belleği az.
    onnx paketi yoksa asıl dosya kullanılır."""
    out = path.with_name(path.stem + "_main.onnx")
    if out.exists():
        return out
    try:
        import onnx
        from onnx.utils import Extractor
        m = onnx.load(str(path))
        tmp = out.with_suffix(".part")
        onnx.save(Extractor(m).extract_model([m.graph.input[0].name], [m.graph.output[0].name]), str(tmp))
        tmp.replace(out)
        return out
    except Exception:
        return path


def _argmax_model(path: Path) -> Path:
    """Çıktıya ArgMax(eksen 1) düğümü eklenmiş kopya: etiket GPU'da çıkar, CPU'ya yüz başına 19x512x512 float (20 MB)
    yerine 512x512 int64 taşınır ve numpy argmax kalkar (2 Ara profil: render döngüsünün en büyük kalemi). ArgMax
    eşitlikte ilk indeksi seçer (select_last_index=0) = numpy argmax. onnx yoksa asıl dosya."""
    out = path.with_name(path.stem + "_argmax.onnx")
    if out.exists() or path.name.endswith("_argmax.onnx"):
        return out if out.exists() else path
    try:
        import onnx
        from onnx import helper, TensorProto
        m = onnx.load(str(path))
        g = m.graph
        y = g.output[0].name
        g.node.append(helper.make_node("ArgMax", [y], ["etiket"], axis=1, keepdims=0, select_last_index=0))
        del g.output[:]
        g.output.append(helper.make_tensor_value_info("etiket", TensorProto.INT64, ["n", "y", "x"]))
        onnx.checker.check_model(m)
        tmp = out.with_suffix(".part")
        onnx.save(m, str(tmp))
        tmp.replace(out)
        return out
    except Exception:
        return path


ARGMAX_GPU = __import__("os").environ.get("KS_PARSE_ARGMAX_GPU", "1") == "1"


class FaceParser:
    def __init__(self, clahe: bool = True):
        # CLAHE (kırpımın parlaklık kanalında): karanlık film sahnesinde model yüzü arka plan sanıyor;
        # açınca yüz sınıfı payı belirgin artıyor (ölçüm: kutu içi yüz payı %44→%67, %32→%38)
        self._clahe = cv2.createCLAHE(2.0, (8, 8)) if clahe else None
        path = _main_only(fetch("faceparse"))
        path = str(_argmax_model(path) if ARGMAX_GPU else path)
        so = ort.SessionOptions()
        so.log_severity_level = 3
        self.sess = ort.InferenceSession(path, so, providers=gpu.providers(path))
        self.inp = self.sess.get_inputs()[0].name
        self.out = self.sess.get_outputs()[0].name
        self._lut = np.zeros(19, bool)
        self._lut[list(FACE_CLASSES)] = True
        self._never = np.zeros(19, bool)
        self._never[list(NEVER_CLASSES)] = True

    @staticmethod
    def _etiket(y: np.ndarray) -> np.ndarray:
        """Model çıktısı: ArgMax'lı modelde (N, 512, 512) etiket, asıl modelde (N, 19, 512, 512) logit."""
        return y.astype(np.uint8) if y.ndim == 3 else _argmax_kanal(y)

    # ------------------------------------------------------------------ yardımcılar
    @staticmethod
    def _affine(box, kps) -> np.ndarray:
        """Kareden 512x512 kırpıma 2x3 matris (dönme + ölçek + öteleme)."""
        x1, y1, x2, y2 = [float(v) for v in box]
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        side = max(x2 - x1, y2 - y1) * SCALE
        ang = 0.0
        if kps is not None:
            k = np.asarray(kps, np.float32).reshape(-1, 2)
            d = k[1] - k[0]  # sol göz → sağ göz
            ang = float(np.degrees(np.arctan2(d[1], d[0])))
            if abs(ang) > 60:  # tutarsız nokta: döndürme yok
                ang = 0.0
        M = cv2.getRotationMatrix2D((cx, cy), ang, SIZE / side)
        M[:, 2] += (SIZE / 2 - cx, SIZE / 2 - cy)
        return M

    def _post(self, lab: np.ndarray, box_side_px: float, s: float) -> np.ndarray:
        """Kırpım etiketinden (512x512) temiz yüz maskesi (uint8 0/255)."""
        m = self._lut[lab].astype(np.uint8)
        n, cc, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
        if n <= 1:
            return np.zeros_like(m)
        # SCRFD kutusunun kırpımdaki karşılığı (merkez kare); kırpıma giren komşu yüzler bunun dışında kalır.
        # Kutuyla en çok örtüşen bileşen + alanının yarıdan fazlası kutuda olan parçalar (karanlık yüzde
        # cilt parçalı çıkabiliyor)
        h = SIZE / SCALE / 2
        a, b = int(SIZE / 2 - h), int(SIZE / 2 + h)
        inside = np.bincount(cc[a:b, a:b].ravel(), minlength=n)
        inside[0] = 0
        if inside.max() == 0:
            return np.zeros_like(m)
        area = stats[:, cv2.CC_STAT_AREA]
        keep = inside * 2 > area
        keep[inside.argmax()] = True
        keep[0] = False
        # kopuk küçük parçalar (saç arası parlama, arka plan) atılır: en büyük tutulan parçanın %15'inden küçükler
        big = area[keep].max() if keep.any() else 0
        keep &= area >= 0.15 * big
        m = keep[cc].astype(np.uint8)
        # delik doldurma: dış sınırdan erişilemeyen sıfırlar
        cnts, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        m = cv2.drawContours(np.zeros_like(m), cnts, -1, 1, cv2.FILLED)
        # cilt bileşeni saçı çevreleyebilir (arkadan profil: yüz + ense halka olur); doldurma yalnız
        # arka plan sanılan karanlık yüz parçalarını kapatsın, saç/kulak/boyun açılmasın
        m[self._never[lab]] = 0
        r = int(round(abs(DILATE) * box_side_px * s))  # kırpım pikselinde; DILATE < 0 → içe çekme
        if r > 0:
            k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
            m = cv2.dilate(m, k) if DILATE > 0 else cv2.erode(m, k)
        return m * 255

    # ------------------------------------------------------------------ ana API
    def labels(self, img_bgr: np.ndarray, boxes, kpss=None) -> tuple[np.ndarray, list[np.ndarray]]:
        """Ham sınıf haritaları (N,512,512) uint8 ve her yüzün 2x3 kırpım matrisi."""
        kpss = kpss if kpss is not None else [None] * len(boxes)
        Ms, crops = [], []
        for box, kps in zip(boxes, kpss):
            M = self._affine(box, kps)
            crop = cv2.warpAffine(img_bgr, M, (SIZE, SIZE), flags=cv2.INTER_LINEAR,
                                  borderMode=cv2.BORDER_CONSTANT, borderValue=0)
            if self._clahe is not None:
                lab = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB)
                lab[..., 0] = self._clahe.apply(lab[..., 0])
                crop = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            Ms.append(M)
            crops.append(crop)
        if not crops:
            return np.zeros((0, SIZE, SIZE), np.uint8), []
        x = np.stack(crops)[..., ::-1].astype(np.float32)
        x = ((x - MEAN) / STD).transpose(0, 3, 1, 2)
        # Parça parça: kalabalıkta (Amadeus saray, ~17 yüz) tek toplu çağrı Resize'da 338 MB isteyip GPU arenasını
        # aşıyordu (2026-11-29). Yüz başına çıktı 19×512×512 float.
        labs = [self._etiket(self.sess.run([self.out], {self.inp: np.ascontiguousarray(x[i:i + PARSE_BATCH])})[0])
                for i in range(0, len(x), PARSE_BATCH)]
        return np.concatenate(labs).astype(np.uint8), Ms

    def masks(self, img_bgr: np.ndarray, boxes, kpss=None, scores=None) -> list[np.ndarray]:
        """Her yüz için kare boyutunda bool yüz maskesi (saç, kulak, boyun, şapka, giysi hariç)."""
        h, w = img_bgr.shape[:2]
        labs, Ms = self.labels(img_bgr, boxes, kpss)
        out = []
        self.son_sac = []       # her yüz için kare boyu saç maskesi (video._parse_hold: dönen başta saçı tutmasın)
        kl = kpss if kpss is not None else [None] * len(boxes)
        sl = scores if scores is not None else [0.0] * len(boxes)
        for lab, M, box, kps, sc in zip(labs, Ms, boxes, kl, sl):
            small = kps is not None and float(box[3] - box[1]) < SMALL_FACE_PX
            s = abs(M[0, 0] + 1j * M[0, 1])  # ölçek (kare px → kırpım px)
            side = max(float(box[2] - box[0]), float(box[3] - box[1]))
            m = self._post(lab, side, s)
            # yalnız kırpımın karede kapladığı dikdörtgene geri çiz
            Mi = cv2.invertAffineTransform(M)
            corners = np.array([[0, 0, 1], [SIZE, 0, 1], [0, SIZE, 1], [SIZE, SIZE, 1]], np.float32) @ Mi.T
            x0, y0 = np.floor(corners.min(0)).astype(int)
            x1, y1 = np.ceil(corners.max(0)).astype(int)
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w), min(y1, h)
            full = np.zeros((h, w), bool)
            if x1 > x0 and y1 > y0:
                Mr = Mi.copy()
                Mr[:, 2] -= (x0, y0)
                roi = cv2.warpAffine(m, Mr, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderValue=0)
                full[y0:y1, x0:x1] = roi > 127
            sac = np.zeros((h, w), bool)
            if x1 > x0 and y1 > y0:
                sac[y0:y1, x0:x1] = cv2.warpAffine((lab == 17).astype(np.uint8), Mr, (x1 - x0, y1 - y0),
                                                   flags=cv2.INTER_NEAREST, borderValue=0).astype(bool)
            self.son_sac.append(sac)
            bx1, by1, bx2, by2 = [float(v) for v in box]
            mx, my = (bx2 - bx1) * CLIP, (by2 - by1) * CLIP
            cx0, cy0 = max(int(bx1 - mx), 0), max(int(by1 - my), 0)
            cx1, cy1 = min(int(np.ceil(bx2 + mx)), w), min(int(np.ceil(by2 + my)), h)
            full[:cy0] = False
            full[cy1:] = False
            full[:, :cx0] = False
            full[:, cx1:] = False
            if kps is not None:
                self._axis_clip(full, np.asarray(kps, np.float32))
                if FACE_ELL > 0 and not small and full.any():
                    # Gölgede kalan burun/ağız/çene bölütlemede kare kare kayboluyor; kabuk onu düz bir kirişle
                    # kesiyordu (kullanıcı 30 Kas sabah "harita/titreme", #19 27 sn). Göz-ağız noktalarından çizilen
                    # küçük oval (kararlı) eklenir; saç yine video tarafında çıkarılır.
                    full |= self.ellipse_mask((h, w), np.asarray(kps, np.float32), FACE_ELL)
            if small:
                area = max((bx2 - bx1) * (by2 - by1), 1.0)
                # Çok küçük yüz (< TINY_FACE_PX): ayrıştırıcı 30 px yüzü büyütünce tamamen arka plan diyor (About Time
                # #21 13 sn yürüyen kadın: yüz 0.74 skorla bulunuyor, ten %0 → yüz de kararıyordu). Set kliplerinde
                # < 50 px, skor ≥ 0.6 olan 45 yüzün 45'i gerçek yüz (önden/profil), ense kutusu yok (30 Kas).
                tiny = float(box[3] - box[1]) < TINY_FACE_PX and sc >= TINY_SCORE
                if full.sum() >= ELL_MIN_FILL * area or tiny:
                    # Elipsin yanlarına saç giriyordu (GoT 25:10 Sansa/Catelyn, kullanıcı): ayrıştırmanın saç/kulak/
                    # boyun dediği pikseller elipsten çıkar. Yüz derisi titrese de saç etiketi kararlı.
                    ell = self.ellipse_mask((h, w), np.asarray(kps, np.float32))
                    nv = np.zeros((h, w), np.uint8)
                    if x1 > x0 and y1 > y0:
                        nv[y0:y1, x0:x1] = cv2.warpAffine(self._never[lab].astype(np.uint8), Mr, (x1 - x0, y1 - y0),
                                                          flags=cv2.INTER_NEAREST, borderValue=0)
                    full = ell & ~cv2.dilate(nv, np.ones((3, 3), np.uint8)).astype(bool)
                else:
                    full = np.zeros((h, w), bool)
            out.append(full)
        return out

    @staticmethod
    def ellipse_mask(shape, kps: np.ndarray, k: float = ELL_SMALL) -> np.ndarray:
        """5 noktadan yüz elipsi (_axis_clip ile aynı ELL_* oranları), kare boyutunda bool."""
        e, mo = kps[:2].mean(0), kps[3:5].mean(0)
        d = mo - e
        L = float(np.hypot(*d))
        m = np.zeros(shape, np.uint8)
        if L < 1:
            return m.astype(bool)
        c = e + ELL_C * d
        ang = float(np.degrees(np.arctan2(d[1], d[0])))
        cv2.ellipse(m, (int(round(c[0])), int(round(c[1]))), (max(1, int(ELL_A * L * k)), max(1, int(ELL_B * L * k))),
                    ang, 0, 360, 1, -1)
        return m.astype(bool)

    @staticmethod
    def _axis_clip(full: np.ndarray, kps: np.ndarray) -> None:
        """Göz ortası → ağız ortası ekseninde (göz 0, ağız 1) yüz elipsi (ELL_*) dışını kapatır: çene altındaki
        boyun ve alnın üstündeki saç, model cilt sansa da açılmaz (yakın plan profilde boyun ve saç
        tutamları açılıyordu, Mentalist 4:05). Eksen yüzle döner, profilde de çalışır."""
        ys, xs = np.nonzero(full)
        if not len(ys):
            return
        e, m = kps[:2].mean(0), kps[3:5].mean(0)
        d = m - e
        n2 = float(d @ d)
        if n2 < 1:
            return
        t = ((xs - e[0]) * d[0] + (ys - e[1]) * d[1]) / n2           # eksen boyunca
        u = ((xs - e[0]) * d[1] - (ys - e[1]) * d[0]) / n2           # enine (aynı birim)
        bad = ((t - ELL_C) / ELL_A) ** 2 + (u / ELL_B) ** 2 > 1
        full[ys[bad], xs[bad]] = False

    def mask(self, img_bgr: np.ndarray, face_box, kps=None) -> np.ndarray:
        """Tek yüz: kare boyutunda bool maske."""
        return self.masks(img_bgr, [face_box], None if kps is None else [kps])[0]
