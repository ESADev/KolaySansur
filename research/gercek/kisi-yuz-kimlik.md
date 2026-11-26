# Gerçek film/dizi modu: kişi maskesi, yüz/kafa, cinsiyet/yaş, kimlik modelleri

Tarih: 2026-11-25. Kapsam: RTX 4070 Laptop (8 GB), onnxruntime-gpu 1.31 + TensorRT, torch yok.
Tüm dosya listeleri ve boyutlar HF API'den (`https://huggingface.co/api/models/<repo>?blobs=true`) çekildi,
lisanslar model kartı / GitHub LICENSE / README'den okundu. Hiçbir model indirilmedi.

Hız notu: yayınlanan gecikmeler T4 veya 3090 + TensorRT FP16 ölçümü. RTX 4070 Laptop pratikte T4'ün
yaklaşık 1.5–2 katı hızlı, 3090'ın biraz altında. Tablodaki "4070L tahmini" sütunu bu oranla
kabaca çevrildi, **ölçülmedi**. Ön/son işlem (maske yeniden boyutlama, NMS) hariç.

Lisans özeti: kişisel/offline kullanımda hepsi çalışır. Dağıtılan ya da ticari bir ürüne
dönüşecekse **AGPL** (Ultralytics YOLO), **CC-BY-NC** (MiVOLO v2), **insightface "non-commercial
research only"** (SCRFD, buffalo_l, genderage) ve **NVIDIA SegFormer lisansı** sorun çıkarır.
Her başlıkta temiz lisanslı yedek ayrıca verildi.

---

## 1. Kişi instance segmentasyonu

Projede zaten olanlar: anime için RTMDet tabanlı `Faor-Mati/anime-character-segmentation`
(mmdeploy ONNX) + ISNet maske iyileştirici, `square-zero-labs/sam2.1-tiny-video-onnx` ve
`hkchengrex/Cutie-onnx` ile maske yayma. Gerçek mod için yalnızca **ilk kare dedektörü/segmentörü**
değişmeli; iyileştirme (SAM2 kutu istemi) ve yayma (Cutie) aynen kullanılabilir.

COCO maskeleri poligon etiketli olduğu için COCO'da eğitilmiş her modelin saç/kıyafet kenarı
kabadır. Kenar kalitesi dedektörden değil, arkadaki SAM2 iyileştirmesinden gelecek.

### Kısa liste

| # | Model | Repo / dosya | Boyut | Lisans | ONNX hazır mı? | Kalite (COCO mask AP50:95) | Hız |
|---|---|---|---|---|---|---|---|
| 1 | **RF-DETR-Seg-M** (DINOv2 omurga, NMS'siz) | `Roboflow/rf-detr-seg-medium` → `model.safetensors` | 142.8 MB | **Apache-2.0** | Hayır (resmi). Bir kez `pip install rfdetr` + `model.export()` (torch, ayrı venv). Hazır topluluk exportu: `davidkodar/rf-detr-seg-medium-onnx` → `rf_detr_seg_medium_v1.onnx` 139.3 MB (lisans alanı boş, doğrulanmamış) | 45.3 (432×432) | T4 TRT 5.9 ms → 4070L ≈ 4–6 ms |
| 2 | **RF-DETR-Seg-L / XL** | `Roboflow/rf-detr-seg-large`, `Roboflow/rf-detr-seg-xlarge` | 145 MB / ~? | **Apache-2.0** | Aynı (export gerekli) | 47.1 (504) / 48.8 (624) | T4 8.8 / 13.5 ms |
| 3 | **RTMDet-Ins-s/m/l/x** (OpenMMLab) | `tori29umai/rtmdet-ins-onnx-person-masks` → `models/m/rtmdet-ins_m_640x640.onnx` (115.7 MB), `models/l/…` (239 MB), `models/x/…` (425.6 MB), `models/s/…` (43.2 MB) | 43–426 MB | **Apache-2.0** (mmdet COCO ağırlıkları) | **Evet**, mmdeploy exportu, statik 1×3×640×640, çıktı `dets/labels/masks` | s 38.7 / m 42.1 / l 43.7 / x 44.6 | 3090 TRT: s 1.93, m 2.69, l 3.68, x 5.31 ms → 4070L ≈ 3–8 ms |
| 4 | YOLO26-seg / YOLO11-seg (Ultralytics) | `EdgeFirst/yolo26-seg` → `onnx/yolo26m-seg-fp16.onnx` (47.4 MB) / `onnx/yolo26s-seg-fp32.onnx`; `EdgeFirst/yolo11-seg` → `onnx/yolo11m-seg-fp32.onnx` (89.9 MB) | 6–95 MB | **AGPL-3.0** | **Evet** | YOLO26-M 44.0, YOLO11-M 38.5 | T4 6.3 / 6.9 ms |
| 5 | SAM2.1 (iyileştirici, dedektör değil) | `onnx-community/sam2.1-hiera-tiny-ONNX` → `onnx/vision_encoder_fp16.onnx(+_data)` 67 MB, `onnx/prompt_encoder_mask_decoder_fp16.onnx(+_data)` 10.5 MB | ~78 MB | Apache-2.0 (SAM2) | Evet (projede video sürümü zaten var) | Kutu istemiyle en iyi kenar | encoder kare başı bir kez |
| 6 | İnsan parsing (kıyafet/kol/bacak sınıfları, instance değil) | `Xenova/segformer_b2_clothes` → `onnx/model_fp16.onnx` 55.5 MB (kaynak `mattmdjaga/segformer_b2_clothes`); `sayeed99/segformer_b3_clothes` (safetensors) | 55–110 MB | NVIDIA SegFormer lisansı (**ticari olmayan araştırma**) | Evet (b2) | ATR 18 sınıf: Hat, Hair, Upper-clothes, Skirt, Pants, Dress, Face, Left/Right-arm, Left/Right-leg, Scarf…; mean acc 0.80 | kişi kırpıntısı başına hafif |
| 7 | Sapiens2-seg 0.4B (28 vücut parçası) | `facebook/sapiens2-seg-0.4b` | 1.63 GB | Sapiens2 License (kullanım serbest, gözetim amaçlı kullanım yasak) | Hayır | En ayrıntılı parsing | 1024×768, 1.26 TFLOP, 8 GB'da yavaş, toplu iş için uygun değil |

Kaynaklar: RF-DETR README (segmentasyon tablosu, T4/TRT FP16, Apache-2.0 notu:
"every RF-DETR-Seg size (Nano through 2XLarge) … Apache 2.0"), mmdetection `configs/rtmdet/README.md`,
`tori29umai/rtmdet-ins-onnx-person-masks` kartı.

### Öneri

- **Birincil: RTMDet-Ins-m (veya l) ONNX, `tori29umai/rtmdet-ins-onnx-person-masks`.** Bugün
  indirilip ORT'de çalışır, Apache, ve anime segmentörüyle aynı mmdeploy çıktı biçiminde (`dets`,
  `labels`, `masks`), yani `instances.py` neredeyse aynen kullanılır. Sınıf 0 (person) süzülür, kart
  önerisi `score_thr=0.30`, `mask_overlap_thr=0.85` mask-NMS.
- **Kalite yükseltmesi: RF-DETR-Seg-M/L.** COCO mask AP'de aynı hızda RTMDet'in ~3 puan, YOLO11'in
  ~7 puan üstünde, Apache. Bedeli tek seferlik torch'lu export (ayrı geçici venv; çalışma anında torch
  gerekmez). Dikkat: varsayılan girdi 432/504 px. 1080p karede uzaktaki küçük insanlar kaybolabilir.
  Küçük insan sorunu çıkarsa L/XL'e çık ya da kareyi döşeyerek çalıştır.
- **Kenar: her iki durumda da dedektör kutusunu SAM2.1'e kutu istemi olarak ver**, sonra Cutie ile yay
  (mevcut altyapı). Sansürde güvenli taraf maskeyi birkaç piksel genişletmek.
- **İnsan parsing (6)** cinsiyet değil, "kol/bacak/omuz açık mı" kararı için değerli bir ek sinyal.
  Lisansı ticari değil, ama offline kişisel araçta sorun değil.
- YOLO-seg'den uzak dur. Hem AGPL, hem RF-DETR tablosuna göre aynı gecikmede daha düşük AP veriyor.

### Riskler
- Kalabalık/üst üste binen insanlarda COCO modelleri tek kişiyi iki kez ya da iki kişiyi tek maske
  verebilir (tori29umai kartı: mask-overlap NMS olmadan çift tespit görüldü).
- Kısmi bedenler (yakın plan, kadrajdan taşan) COCO'da az. Göğüs/yakın planlarda maske kaçabilir.
  Anime tarafındaki "kareyi dolduran beden" kuralına benzer bir geri dönüş gerekecek.
- `davidkodar/…`, `bukuroo/RF-DETR-Seg-ONNX` (eski "preview" sürüm) gibi topluluk exportlarının giriş/çıkış
  sözleşmesi belgelenmemiş. Kendi exportumuz daha güvenli.

---

## 2. Yüz ve kafa tespiti

Yüz tespiti 5 noktalı landmark vermeli, çünkü ArcFace/AdaFace/SFace hizalaması (112×112) bu
noktalara dayanır. YOLO tabanlı yüz dedektörlerinin çoğu landmark vermez.

| # | Model | Repo / dosya | Boyut | Lisans | ONNX | Kalite (WIDER val Easy/Med/Hard) | Landmark | Hız |
|---|---|---|---|---|---|---|---|---|
| 1 | **SCRFD-10G (bnkps)** | `deepghs/insightface` → `buffalo_l/det_10g.onnx` (aynı dosya `immich-app/buffalo_l` → `detection/model.onnx`) | 16.9 MB | **insightface: ticari olmayan araştırma** | Evet | 95.16 / 93.87 / 83.05 | 5 nokta | ~5 ms (V100 ölçümü 4.9 ms, 640) |
| 2 | SCRFD-34G (gnkps) | `RuteNL/SCRFD-face-detection-ONNX` → `34g_gnkps.onnx` | 39.4 MB | Kart "apache-2.0" diyor ama yeniden yükleme. Asıl lisans insightface (ticari değil) | Evet | 96.06 / 94.92 / 85.29 | 5 nokta | ~12 ms |
| 3 | **YuNet** (OpenCV Zoo) | `opencv/face_detection_yunet` → `face_detection_yunet_2023mar.onnx` | 0.23 MB | **MIT** | Evet | 0.884 / 0.866 / 0.750 | 5 nokta | <1–2 ms (CPU'da bile hızlı) |
| 4 | deepghs gerçek yüz (YOLOv8/11) | `deepghs/real_face_detection` → `face_detect_v0_m_yv11/model.onnx` (80.3 MB), `_s_yv11` 37.8 MB, `_l_yv11` 101.4 MB | 10–175 MB | Belirtilmemiş (Ultralytics eğitimi, AGPL riski) | Evet | kendi testleri: mAP50 0.76 (m) | **Yok** | YOLO-m ~5 ms |
| 5 | YOLOv8x yüz+kişi (MiVOLO'nun dedektörü) | `iitolstykh/YOLO-Face-Person-Detector` → `yolov8x_person_face.pt` | 136.7 MB | **AGPL-3.0** | Hayır (.pt; export için ultralytics) | Yüz ve kişiyi birlikte veriyor, MiVOLO eşlemesi için | Yok | yavaş (x boyu) |

**Kafa tespiti** (yüz görünmüyorken, arkadan, saç dahil "baş bölgesi"):

| # | Model | Repo / dosya | Boyut | Lisans | ONNX | Kalite |
|---|---|---|---|---|---|---|
| 1 | **deepghs gerçek kafa** | `deepghs/real_head_detection` → `head_detect_v0_m_yv11/model.onnx` 80.3 MB (s: 37.8 MB, l: 101.4 MB) | 10–175 MB | Belirtilmemiş (YOLO, AGPL riski) | **Evet** | mAP50 0.807 / F1 0.80 (m); anime + gerçek fotoğraf, `dghs-realutils` `detect_heads` ile aynı API |
| 2 | YOLO kafa (CrowdHuman tarzı) | `wesjos/YOLO-head-detection` → `11m-head.pt` 40.5 MB, `11s-head.pt` | 5–52 MB | AGPL-3.0 | Hayır (.pt) | kalabalık sahneye yönelik |
| 3 | YOLO26n CrowdHuman kafa+tam beden | `wesjos/YOLO26n-Crowdhuman-Head-FullBody-Detection` → `best.pt` 5.6 MB | 5.6 MB | AGPL-3.0 + CC-BY-NC-4.0 | Hayır | kafa ve görünür/tam beden kutuları birlikte |

### Öneri
- **Yüz: SCRFD-10G (`buffalo_l/det_10g.onnx`).** Zor/küçük yüzlerde YuNet'ten belirgin iyi
  (Hard 83.0 / 75.0), 5 landmark veriyor, aynı paketteki ArcFace ile uyumlu. Lisans temiz olmalıysa
  **YuNet (MIT)**: çok küçük, 10–300 px yüz aralığında eğitilmiş (OpenCV Zoo notu), filmlerde
  büyük yakın plan yüzleri kaçırabilir. Bunun için kareyi küçültüp ikinci geçiş yapılmalı.
- **Kafa: `deepghs/real_head_detection` (m_yv11).** Projedeki `imgutils.detect.head` ile aynı
  aile ve aynı ön/son işlem, kod değişikliği minimum. "Yüz açık kalsın" kararında yüz kutusu (SCRFD) +
  kafa kutusu (deepghs) birleşimi kullanılmalı.
- Yüz/kafayı kişiye bağlamak: kafa kutusunun kişi maskesi içinde kalma oranıyla eşleştir
  (MiVOLO da yüz↔kişi eşlemesini bu tür bir kutu kesişimiyle yapıyor).

### Riskler
- insightface lisansı (README: *"models … are available for non-commercial research purposes only"*;
  2025-11 güncellemesi: buffalo_l için lisans `recognition-oss-pack@insightface.ai` üzerinden).
  HF'teki "apache/mit" etiketli SCRFD kopyaları (RuteNL, kunkunlin1221, immich) bu kısıtı kaldırmaz.
- deepghs gerçek yüz/kafa modelleri landmark vermiyor ve lisans alanı boş.

---

## 3. Cinsiyet ve yaş (çocuk/yetişkin), yüz görünmese de

| # | Model | Repo / dosya | Boyut | Lisans | ONNX | Girdi | Kalite | Yüzsüz çalışır mı? |
|---|---|---|---|---|---|---|---|---|
| 1 | **MiVOLO v2** (yüz+beden VOLO transformer) | `iitolstykh/mivolo_v2` → `model.safetensors` | 115.1 MB | Ağırlık **CC-BY-NC-4.0**, kod Apache-2.0 | Hayır. Bir kez export gerekli. Kanıtlanmış yol: `Sam-Apostel/mivolo-v2-age-onnx` (`mivolo_v2_age.onnx` 117.8 MB, opset 18, dynamo, **yalnız yaş çıkışı**; kartta "Apache" yazması hatalı, ağırlık NC) | Yüz ve beden kırpıntısı ayrı ayrı 384×384, `[1,6,384,384]` | LAGENDA yüz+beden: yaş MAE 3.65, CS@5 74.5, cinsiyet %97.99; Adience cinsiyet %97.3 | **Evet**: yüz girişi boş (siyah) verilir. v1 IMDB ölçümü: yalnız beden cinsiyet **%96.48**, yaş MAE 6.87 |
| 2 | **Awiros PAR** (ConvNeXt V2 Tiny, 17 başlık) | `Awiros/person-attribute-recognition` → `person-attribute-recognition-model-17-attrs.onnx` | 112 MB | "other" (lisans metni repoda yok, **belirsiz**) | **Evet** | kişi kırpıntısı (I/O kartta belgelenmemiş, ONNX'ten okunmalı) | Gerçek kamera benchmark: cinsiyet %91.6, yaş %73.5, **kol uzunluğu %86.2, alt giysi uzunluğu %89.0, baş aksesuarı %84.7**, yön %82.3 | **Evet**, arkadan/yandan/kısmi görüntüye yönelik eğitilmiş |
| 3 | Pedestrian gender (BEiT-base, PETA) | `NTQAI/pedestrian_gender_recognition` → `model.onnx` | 365.3 MB | **Apache-2.0** (PETA verisi araştırma amaçlı) | **Evet** | 224×224 beden kırpıntısı | PETA eval doğruluk %91.1 | **Evet** (tamamen beden tabanlı). Yaş yok |
| 4 | CLIP/SigLIP gömme + küçük sınıflayıcı (veya sıfır atış) | `deepghs/siglip_onnx` → `google/siglip-base-patch16-384/image_encode.onnx` (373 MB) + `text_encode.onnx`; `deepghs/clip_onnx` → `openai/clip-vit-base-patch16/…` | 350–1300 MB | SigLIP Apache-2.0, CLIP MIT | **Evet** (`realutils.metrics.siglip/clip` ile aynı) | 224–512 | Awiros ölçümü: dondurulmuş PE-Core-G14 + XGBoost cinsiyet **%96.0**, yaş %82.6. Büyük genel gömmeler küçük uzmanı geçebiliyor | Evet. Sıfır atış metinle ("a photo of a woman/man/child") hemen. Kendi etiketlerimizle lojistik regresyon numpy/sklearn ile, torch'suz |
| 5 | insightface genderage | `deepghs/insightface` → `buffalo_l/genderage.onnx` | 1.3 MB | insightface (ticari değil) | Evet | 96×96 hizalı yüz | Kaba. Yaş tahmini zayıf, çocuk/yetişkin için güvenilmez | **Hayır** (yalnız yüz) |
| 6 | FairFace gender (ViT) | `onnx-community/fairface_gender_image_detection-ONNX` → `onnx/model_fp16.onnx` 171.8 MB (kaynak `dima806/…`, Apache-2.0) | 50–343 MB | Apache-2.0 (FairFace verisi CC-BY-4.0) | Evet | 224 yüz | yüz tabanlı | Hayır |
| 7 | idolsankaku tagger (gerçek fotoğraf etiketleyici) | `deepghs/idolsankaku-swinv2-tagger-v1` → `model.onnx` 420 MB | 420 MB | Apache-2.0 | Evet (`realutils.tagging`) | 448 | `1girl/female/male` + `sleeveless`, `miniskirt` gibi kıyafet etiketleri | Evet, ama alan Asya idol fotoğrafları; film karelerinde kalibrasyon gerekir |

### Öneri
- **Birincil: MiVOLO v2'yi bir kez ONNX'e çevir, cinsiyet + yaş çıkışlarıyla.** Hem yüz hem beden
  girdisi alan, yüz yokken yalnız bedenle çalışan tek olgun model bu. Yaşı sürekli verdiği için
  "çocuk mu" eşiği (ör. <12 / <15) doğrudan konur. Export: `Sam-Apostel` reçetesi
  (`torch.onnx.export(…, opset_version=18, dynamo=True)`, transformers 4.51.0), çıkışlara
  `gender_probs` eklenerek. Torch yalnız export venv'inde, çalışma anında gerekmez. Batch
  dinamik yapılmalı.
- **İkinci görüş / yüzsüz kurtarma: Awiros PAR ONNX.** Hazır ONNX, arkadan görünüşe göre eğitilmiş,
  üstelik kol uzunluğu, alt giysi uzunluğu ve baş aksesuarı başlıkları doğrudan tesettür kararına
  girdi olur. Lisans belirsiz, ticari dağıtımdan önce Awiros'a sorulmalı. Etiket sırası ONNX
  çıkışlarından çözülmeli.
- **Lisans temiz yedek: `NTQAI/pedestrian_gender_recognition` (Apache, ONNX hazır) + SigLIP
  gömmesi üzerinde kendi lojistik regresyonumuz** (yaş sınıfı: çocuk/genç/yetişkin). SigLIP gömmesi
  aynı zamanda kimlik ipucu olarak da kullanılabilir.
- Karar bir karede değil **iz (track) boyunca** verilmeli: kare başı olasılıkları yüz görünürlüğü,
  kırpıntı boyutu ve güvenle ağırlıklandırıp ortala. Yüzlü karelerden gelen karar yüzsüz karelere taşınır
  (anime tarafındaki "kafasız iz cinsiyeti" mantığı).

### Riskler
- MiVOLO v2 ağırlıkları CC-BY-NC-4.0 (HF kartı). Ticari dağıtımda kullanılamaz. HF'teki "apache"
  etiketli aynalar (`Mitroshenkov87/…`, `Sam-Apostel/…`, `panopstor/MiVOLO-mirror`) bunu değiştirmez.
- Beden tabanlı cinsiyet uzun saç, bol kıyafet ve tesettürlü erkek/kadın karışıklığında hata yapar.
  PETA/PA100K tarzı veriler güvenlik kamerası alanından gelir, film ışığı ve kadrajı farklıdır.
- Çocuk/yetişkin sınırı 12–17 yaş aralığında tüm modellerde gürültülü. Eşik yakınındaki izler
  "belirsiz → katı kural" ile ele alınmalı.
- insightface genderage tek başına çocuk tespiti için yeterli değil.

---

## 4. Çekimler arası kimlik gömmesi

Önemli gerçek: beden re-ID (OSNet, CLIP-ReID) **kıyafet görünüşünü** öğrenir. Filmde karakter
sahneler arasında kıyafet değiştirdiği için beden gömmesi yalnız **aynı sahne/aynı kıyafet** içinde
güvenilir. Çekimler ve sahneler arası bağın omurgası yüz gömmesi olmalı.

### Yüz

| # | Model | Repo / dosya | Boyut | Lisans | ONNX | Kalite | Not |
|---|---|---|---|---|---|---|---|
| 1 | **ArcFace R50 WebFace600K (buffalo_l)** | `deepghs/insightface` → `buffalo_l/w600k_r50.onnx` (= `immich-app/buffalo_l` → `recognition/model.onnx`) | 174.4 MB | insightface (**ticari değil**) | Evet | LFW 99.83, CFP-FP 99.33, AgeDB 98.23, IJB-C(E4) 97.25, MR-ALL 91.25 | 112×112 hizalı, 512-d. SCRFD landmark'ı ile hizalanır |
| 2 | ArcFace R100 Glint360K (antelopev2) | `immich-app/antelopev2` → `recognition/model.onnx` | 260.7 MB | insightface (ticari değil) | Evet | buffalo_l'den biraz iyi | daha ağır |
| 3 | **AuraFace v1** (ArcFace yöntemi, ticari veriyle eğitilmiş) | `fal/AuraFace-v1` → `glintr100.onnx` | 260.7 MB | **Apache-2.0** | Evet | LFW 99.65, CFP-FP 95.19, AgeDB 96.10 | Ticari temiz seçenek. Aynı repodaki `scrfd_10g_bnkps.onnx` ve `genderage.onnx` insightface lisanslı kalır |
| 4 | AdaFace IR101 WebFace12M | `minchul/cvlface_adaface_ir101_webface12m` → `model.safetensors` | 261 MB | Kod MIT. Ağırlıklar araştırma verisiyle (WebFace) eğitilmiş, lisans alanı boş | Hayır (export gerekli) | Düşük kaliteli/bulanık yüzde ArcFace'ten iyi (kalite uyarlamalı margin) | Film karelerindeki bulanık yüzler için ilginç, ama export maliyeti var |
| 5 | SFace (MobileFaceNet) | `opencv/face_recognition_sface` → `face_recognition_sface_2021dec.onnx` | 38.7 MB | **Apache-2.0** | Evet | LFW 99.40 | Hafif, temiz lisans, YuNet ile eşleşik. Zor durumda ArcFace'in altında |

### Beden (arkadan görünüş, aynı sahne içi)

| # | Model | Repo / dosya | Boyut | Lisans | ONNX | Not |
|---|---|---|---|---|---|---|
| 1 | **OSNet x0.25 MSMT17** | `anriha/osnet_x0_25_msmt17` → `osnet_x0_25_msmt17.onnx` | 0.9 MB | MIT (torchreid) | **Evet** | 256×128, 512-d. Çok hızlı, BoT-SORT/StrongSORT standardı |
| 2 | OSNet-AIN x1.0 (çok kaynaklı, alan genellemesi iyi) | `LibreYOLO/LibreReID-osnet` → `osnet_ain_x1_0.pt` (8.9 MB); `kaiyangzhou/osnet` → `osnet_ain_x1_0_msmt17_…pth` (17.3 MB) | 9–17 MB | MIT (veri setleri araştırma amaçlı) | Hayır (torchreid ile tek seferlik export) | AIN alan kaymasına (film ışığı) daha dayanıklı |
| 3 | CLIP-ReID ViT-B/16 (Market-1501) | `occurra/person_vit_clip_reid` → `person_vit_clip_reid.onnx` | 344.9 MB | MIT | **Evet**, L2-normalize 512-d | OSNet'ten güçlü ama ağır |
| 4 | Youtu ReID baseline | `opencv/person_reid_youtureid` → `person_reid_youtu_2021nov.onnx` (106.9 MB, int8 26.8 MB) | 27–107 MB | Apache-2.0 | Evet | Temiz lisanslı yedek |

### Öneri
- **Yüz: ArcFace `buffalo_l/w600k_r50.onnx`** (SCRFD-10G ile aynı paket, hizalama hazır). Ticari
  temizlik gerekiyorsa **AuraFace `glintr100.onnx` (Apache)**, dedektör olarak YuNet.
- **Beden: OSNet x0.25 ONNX (iz içi/sahne içi), gerekirse CLIP-ReID ONNX.** Yalnız tracker'ın
  kopan izleri birleştirmesi ve aynı sahnede arkası dönük kişiyi önceki yüzlü ize bağlaması için.
- Kimlik kümeleme: iz başına yüz gömmelerinin kalite ağırlıklı ortalaması (yüz boyutu, SCRFD skoru,
  baş pozu). Kümeler arası birleştirme yalnız yüzle, sahne içi birleştirme yüz + beden + zaman.
  CCIP'teki "aynı formalı karakterleri ayıramama" sorunu (memory notu) gerçekte beden re-ID'de
  aynen var: aynı üniformalı figüranlar. Bu yüzden beden gömmesi sahne sınırını geçmemeli.

### Riskler
- insightface tanıma modelleri ticari değil (bkz. bölüm 2).
- AuraFace CFP-FP (profil) ve AgeDB'de buffalo_l'in 3–4 puan altında. Yan profilde daha çok
  kimlik bölünmesi beklenir.
- Re-ID modelleri güvenlik kamerası verisiyle eğitildi. Film yakın planlarında (yarım beden) gömme
  kalitesi düşer.
- Makyaj, yaşlanma (flashback), maske, gece sahneleri yüz kimliğini böler. Kümeleme eşiği
  dizi/film başına ayarlanabilir olmalı.

---

## Önerilen boru hattı (özet)

```
kare ─► RTMDet-Ins-m (veya RF-DETR-Seg-M) kişi kutu+maske
     ├► SAM2.1 kutu istemiyle maske iyileştirme ─► Cutie ile yayma          (mevcut altyapı)
     ├► SCRFD-10G yüz + 5 nokta  ─► ArcFace w600k_r50 512-d                 (çekimler arası kimlik)
     ├► deepghs real_head_detection (m_yv11) kafa kutusu                    (yüz açıklığı)
     ├► OSNet x0.25 beden gömmesi                                            (sahne içi iz birleştirme)
     └► MiVOLO v2 (yüz+beden, yüz yoksa yalnız beden): cinsiyet + yaş       (iz boyunca ortalama)
          + Awiros PAR: cinsiyet, kol/etek uzunluğu, baş aksesuarı          (yedek/ek sinyal)
```

VRAM kabası (FP16): RTMDet-m ~0.3 GB, SAM2.1-tiny ~0.3 GB, SCRFD+ArcFace ~0.4 GB, MiVOLO ~0.3 GB,
OSNet ihmal edilebilir, PAR ~0.2 GB, Cutie mevcut. 8 GB'a sığar. Hepsi aynı anda yüklenebilir.

## Torch gerektiren tek seferlik exportlar
1. RF-DETR-Seg (seçilirse): `pip install rfdetr`, `RFDETRSegMedium().export()`.
2. MiVOLO v2: cinsiyet + yaş çıkışlı ONNX (Sam-Apostel reçetesi, opset 18).
3. (İsteğe bağlı) OSNet-AIN x1.0, AdaFace IR101.

Hepsi ayrı, geçici bir venv'de yapılır. Ortaya çıkan `.onnx` HF'e özel repo olarak konup projede
`hf_hub_download` ile çekilebilir. Çalışma anı torch'suz kalır.

## Doğrulanmamış / açık noktalar
- Awiros PAR ONNX'inin giriş boyutu, normalizasyonu ve çıkış etiket sırası kartta yok. Dosya açılıp
  okunmalı. Lisansı ("other", metin yok) sorulmalı.
- `davidkodar/rf-detr-seg-medium-onnx` ve diğer topluluk RF-DETR-Seg exportlarının sözleşmesi
  doğrulanmadı.
- deepghs real_face/real_head modellerinin lisansı kartta yok.
- MiVOLO v2'nin yalnız-beden doğruluğu kartta yok. %96.48 v1 (IMDB) ölçümü.
- RTX 4070 Laptop hızları tahmindir. İlk denemede `tools/` altında küçük bir ORT/TRT ölçüm betiğiyle
  ölçülmeli.
