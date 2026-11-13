# KolaySansur: Anime için hazır tespit, segmentasyon ve etiketleme modelleri (Kasım 2026)

Tarih: 2026-11-13. Kapsam: eğitim gerektirmeyen, açık ve **anime/booru/illüstrasyon üzerinde eğitilmiş** modeller. Hedef, İslami/aile hassasiyetine göre sakıncalı karakterleri ve sahneleri tespit edip karartmak ya da blurlamak.

Yöntem: Her modelin Hugging Face dosya listesi `https://huggingface.co/api/models/<repo>/tree/main` ile alındı. Model kartları ham README olarak okundu. Civitai sayfaları `https://civitai.com/api/v1/models/<id>` ile açıldı. GitHub lisansları API'den çekildi. Tagger sözlükleri (`selected_tags.csv` / `config.json`) indirilip etiketler tek tek arandı. İndirilen hiçbir model çalıştırılmadı.

Kanıt notasyonu:
- **[ANIME ✔]**: model kartı ya da kod, eğitim verisinin anime/booru/illüstrasyon olduğunu açıkça söylüyor.
- **[KARMA]**: anime ile gerçek fotoğraf birlikte kullanılmış.
- **[BELİRSİZ]**: eğitim verisi belirtilmemiş.
- **[GERÇEK ✘]**: gerçek fotoğraf üzerinde eğitilmiş, bu projede kullanılmamalı.

---

## 1. Yönetici özeti

**Ana bulgu:** Anzhc'nin göğüs modellerinin kalça, popo, bel ve bacak muadili Anzhc'de **yok**. Aradığınız modelin en iyi karşılığı `aperveyev/booru_yolo` projesi. deepghs bu projenin ONNX/PT aynasını `deepghs/booru_yolo` adıyla barındırıyor. Model, anime karakterlerinde 26 gövde sınıfını tespit ediyor; her bölgenin kapalı ve açık (SFW/NSFW) hali ayrı sınıf. Sınıflar:
- `butt` / `ass`: popo, kapalı / açık
- `belly` / `nopan`: bel-kalça bölgesi, kapalı / iç çamaşırsız
- `bust` / `boob`: göğüs, kapalı / açık
- `shld` / `sideb`: profilden omuz-göğüs, kapalı / açık
- `hip`: yandan tam kalça
- `split` / `sprd` / `vsplt` / `vsprd`: bacak açma pozları
- `head`: kafa

Sadece kutu (bbox) veriyor, piksel maskesi yok. Maske, kutunun karakter maskesiyle kesiştirilmesiyle elde edilir.

### Önerilen pipeline (1. tercih)

| Adım | Model (repo / dosya) | Neden |
|---|---|---|
| 0. Anime mi? | `deepghs/anime_real_cls` (imgutils `anime_real`) | Gerçek çekim karelerini ayırır, yanlış alarmı azaltır. [ANIME ✔] |
| 1a. Sahne kapısı (hızlı, her kare veya 5 fps) | `deepghs/anime_dbrating` → `mobilenetv3_large_100_v0_ls0.2/model.onnx` (16 MB) | Danbooru'nun general / sensitive / questionable / explicit sınıfları; 1,2 milyon görselle eğitilmiş. [ANIME ✔] |
| 1b. Sahne ve karakter etiketleri (ana kare veya kırpılmış karakter) | `SmilingWolf/wd-eva02-large-tagger-v3` → `model.onnx` + `selected_tags.csv` (hız için `SmilingWolf/wd-swinv2-tagger-v3`) | Seviye ayarının asıl kaynağı: cleavage, midriff, bare_shoulders, kiss, onsen, skin_tight vb. Tamamı sözlükte doğrulandı (bkz. §3-D). Apache-2.0. [ANIME ✔] |
| 2a. Bölge: göğüs maskesi | `Anzhc/Anzhcs_YOLOs` → `Anzhc Breasts Seg v1 1024s.pt` (veya `…1024m.pt`) | Anime göğüs maskesi. AGPL-3.0. [ANIME ✔] |
| 2b. Bölge: popo, kalça, bel, bacak açma, omuz | `deepghs/booru_yolo` → `yolov8s_aa11/model.onnx` (GitHub'da daha yeni: `models/yolov11m_aa22.pt`) | Anzhc'de olmayan bölgeler. [ANIME ✔] |
| 2c. Bölge: meme ucu ve genital (Seviye 1) | `deepghs/anime_censor_detection` → `censor_detect_v1.0_s/model.onnx` + `01miku/anime-nsfw-segm-yolo26` → `nsfw-anime-medium-x1280.onnx` (segmentasyon maskesi) | İkisi de HF'de, giriş yapmadan indirilebiliyor, kartları MIT. [ANIME ✔] |
| 3. Karakter (instance) maskesi | CartoonSegmentation / AnimeInsSeg: `dreMaz/AnimeInstanceSegmentation` → `rtmdetl_e60.ckpt` + `refine_last.ckpt` | Birden çok karakteri ayrı maske olarak veriyor. Makale: arXiv 2312.01943. MIT. [ANIME ✔] |
| 3-yedek | `deepghs/anime_person_detection` → `person_detect_v1.3_s/model.onnx` (kutu), ardından kutu içinde `skytnt/anime-seg` → `isnetis.onnx` veya `onnx-community/sam2.1-hiera-small-ONNX` (kutu ile yönlendirilmiş SAM) | İkisi de hazır. anime-seg tek bir ön plan maskesi veriyor, karakterleri ayırmıyor; kutuyla kırpınca instance etkisi elde ediliyor. |
| 3b. Ten / kıyafet / yüz parsing | `suzukimain/AnimeSeg` → `models/anime_seg_mask2former_v4.safetensors` (12 sınıf: skin, face, hair, eyes, clothes, accessory…) | "Açık ten" maskesini doğrudan veren tek anime modeli. Lisans belirtilmemiş. [ANIME (repo adı ve README'ye göre), eğitim verisi belirtilmemiş] |
| 4. Yüz ve kafa hariç tutma | Kafa kutusu: `deepghs/anime_head_detection` → `head_detect_v2.0_s_yv11/model.onnx`. Yüz maskesi: `Anzhc/Anzhcs_YOLOs` → `Anzhc Face seg 640 v4 y11n.pt` | Kafa daha kararlı. Anzhc v4 yüz modeli piksel maskesi veriyor. |
| 4b. Eller (aile modunda yüz ve eller hariç) | `deepghs/anime_hand_detection` → `hand_detect_v1.0_s/model.onnx` | [ANIME ✔] |
| 5. Video | Kutu takibi: ByteTrack/BoT-SORT (`roboflow/supervision` MIT). Maske yayılımı: SAM 2.1 (Apache-2.0). Sahne kapısı 5 fps, karar aralıkları EDL olarak tutulur. | Naqi projesinin iki geçişli tasarımı iyi bir referans (§3-G). |

### Yedekler

**Bölge tespiti:**
- 01miku yolo26 tek başına Seviye 1'i kapsar.
- Civitai'deki anime ADetailer modelleri (iç çamaşırı, bel, mayo, leotard, bacak, alt giyim). Tamamı Civitai girişi veya API token gerektiriyor; HTTP 401 doğrulandı.

**Yüz:**
- `deepghs/anime_face_detection` → `face_detect_v1.4_s`
- `Fuyucchi/yolov8_animeface` (safebooru'dan 10 bin görsel, AGPL-3.0)

### Lisans uyarısı

Ultralytics ile eğitilmiş her `.pt` dosyası pratikte AGPL-3.0 yükü taşıyor. Ultralytics'in lisans sayfası, "custom-trained or fine-tuned YOLO models in a proprietary or commercial setting" için Enterprise lisans istiyor. KolaySansur **AGPL-3.0 açık kaynak** yayınlanırsa sorun yok. Kapalı kaynak olacaksa deepghs/booru_yolo/Anzhc/Civitai YOLO'larının hiçbiri temiz değil (§3-I).

---

## 2. Ana tablo

Kısaltmalar: det = kutu, seg = maske, cls = sınıflandırma, tag = çoklu etiket.

| Model | Repo URL | Gerçek dosya adı (doğrulandı) | Görev | Sınıflar | Anime kanıtı | Format | Lisans | Not / güvenilirlik |
|---|---|---|---|---|---|---|---|---|
| Anzhc Breasts Seg v1 | https://huggingface.co/Anzhc/Anzhcs_YOLOs | `Anzhc Breasts Seg v1 1024n.pt` (6,9 MB), `…1024s.pt` (24 MB), `…1024m.pt` (55 MB) | seg | breasts | [ANIME ✔] Kartta "trained on anime images only", yaklaşık 2000 görsel | .pt (YOLOv8-seg) | AGPL-3.0 | mAP50 maske 0.73–0.775 |
| Anzhcs Breast size det cls v8 | aynı | `Anzhcs Breast size det cls v8 640 y11m.pt` (40,6 MB) | det+cls | 15 boyut sınıfı (0 = düz … 14 = ölçülemez) | [KARMA] "illustration and real", yaklaşık 16100 görsel | .pt (YOLO11m) | AGPL-3.0 | Seviyeye göre "büyük göğüs" eşiği olarak kullanılabilir |
| Anzhc Face seg v4 | aynı | `Anzhc Face seg 640 v4 y11n.pt` | seg | face | [KARMA] "illustration, real" (v3 yalnızca illüstrasyon: `Anzhc Face seg 640 v3 y11n.pt`) | .pt | AGPL-3.0 | mAP50 maske 0.80 |
| Anzhc HeadHair seg | aynı | `Anzhc HeadHair seg y8m.pt` / `…y8n.pt` | seg | head (kafa ve saç) | [KARMA] yaklaşık 3180 görsel | .pt | AGPL-3.0 | Yüzü saçla birlikte hariç tutmak için ideal |
| Anzhc Eyes seg | aynı | `Anzhc Eyes -seg-hd.pt` | seg | eye | [ANIME ✔] | .pt | AGPL-3.0 | Bu proje için gereksiz |
| booru_yolo aa11 | https://huggingface.co/deepghs/booru_yolo (kaynak: https://github.com/aperveyev/booru_yolo) | `yolov8s_aa11/model.onnx`, `yolov8s_aa11/model.pt`; GitHub: `models/yolov11m_aa22.pt`, `models/yolov8s_aa11.pt` | det | head, bust, boob, shld, sideb, belly, nopan, butt, ass, split, sprd, vsplt, vsprd, hip, jacko, jackx, ayrıca furry kafaları | [ANIME ✔] "anime/CG character", BOORU CHARS veri setleri | ONNX + .pt | GitHub repoda **lisans yok** (API: None), HF kartında da lisans alanı yok, dolayısıyla **belirsiz**. Üstüne Ultralytics AGPL | aa22: mAP50-95 0.96 (yazar "biraz overfit" diyor). aa modellerinde val kümesi train'in alt kümesi; as03 (`yolov8m_as03`) ayrık val ile mAP50-95 0.894 |
| booru_yolo pp | aynı | `yolov8s_pp12/model.onnx`, `yolov8m_pp13/model.onnx` | det | pns, spr, ptr, fng, cun, pzu, hjb, orl, trb (cinsel eylem sınıfları, "undocumented") | [ANIME ✔] | ONNX | belirsiz | Explicit sahne kapısı olarak kullanılabilir |
| deepghs censor detect | https://huggingface.co/deepghs/anime_censor_detection | `censor_detect_v1.0_s/model.onnx` (eşik 0.238), `censor_detect_v1.0_n/model.onnx` | det | nipple_f, penis, pussy | [ANIME ✔] imgutils docstring: "in anime images", veri seti `deepghs/anime_censor_detection` | ONNX + .pt | MIT (kart). Ultralytics ile eğitildiği için AGPL tartışması var | F1 0.83 |
| 01miku anime NSFW seg | https://huggingface.co/01miku/anime-nsfw-segm-yolo26 | `nsfw-anime-nano-x640.onnx`, `nsfw-anime-medium-x1280.onnx`, `nsfw-anime-xl-x1280.onnx` (ve .pt'leri) | seg | nipple, vagina, penis, anus, pubic hair, female face, male face | [ANIME ✔] adı ve Civitai açıklaması (2619511) | ONNX + .pt (YOLO26) | MIT (kart). Kullanan censor-studio projesi ONNX meta verisinde AGPL notu olduğunu belirtiyor | Nano 640 sürümü yazara göre "real time censoring" için |
| ntd11 anime NSFW seg | Civitai 1313556; HF aynası: https://huggingface.co/Ralph998/nsfw_yolo_segm | HF: `ntd11_anime_nsfw_segm_v5-variant1.pt` | seg | nipples, pussy, anus, penis, testicles, x-ray, cross-section | [ANIME ✔] Illustrious/Noob üretimi görsellerle eğitilmiş | .pt (YOLO11s-seg) | Civitai: yalnızca "Image" ticari izni. HF aynası Apache yazıyor ama yazar başkası, **güvenilmez** | Civitai 68 bin indirme |
| anime person det | https://huggingface.co/deepghs/anime_person_detection | `person_detect_v1.3_s/model.onnx`, `person_detect_v1.1_m/model.onnx`, `person_detect_v0_x/model.onnx` | det | person | [ANIME ✔] AniDet3 veri seti (imgutils `person.py`) | ONNX + .pt | MIT (kart) | F1 0.86 |
| anime head det | https://huggingface.co/deepghs/anime_head_detection | `head_detect_v2.0_s_yv11/model.onnx` (diğerleri: n/m/l/x, yv11 ve v8) | det | head | [ANIME ✔] | ONNX | MIT | F1 0.92–0.93, mAP50 0.96 |
| anime face det | https://huggingface.co/deepghs/anime_face_detection | `face_detect_v1.4_s/model.onnx`, `face_detect_v1.4_n/model.onnx` | det | face | [ANIME ✔] | ONNX | MIT | F1 0.95 |
| anime hand det | https://huggingface.co/deepghs/anime_hand_detection | `hand_detect_v1.0_s/model.onnx` | det | hand | [ANIME ✔] | ONNX | MIT (kart). censor-studio OpenRAIL diyor, kontrol edilmeli | |
| anime halfbody det | https://huggingface.co/deepghs/anime_halfbody_detection | `halfbody_detect_v1.0_s/model.onnx` | det | halfbody | [ANIME ✔] | ONNX | MIT | |
| anime dbrating | https://huggingface.co/deepghs/anime_dbrating | `mobilenetv3_large_100_v0_ls0.2/model.onnx`, `caformer_s36_v0_ls0.2/model.onnx`, `swinv2pv3_v0_ls0.2/model.onnx` | cls | general, sensitive, questionable, explicit | [ANIME ✔] "danbooru rating, 1.2 million images" | ONNX | deepghs (kart) | Video sahne kapısı için en hafif seçenek |
| anime rating (3 sınıf) | https://huggingface.co/deepghs/anime_rating | `mobilenetv3_v1_pruned_ls0.1/model.onnx`, `caformer_s36_plus/model.onnx` | cls | safe, r15, r18 (Sankaku) | [ANIME ✔] | ONNX | deepghs | |
| anime_real_cls | https://huggingface.co/deepghs/anime_real_cls | (imgutils `anime_real`) | cls | anime, real | [ANIME ✔] | ONNX | deepghs | |
| WD EVA02-L v3 | https://huggingface.co/SmilingWolf/wd-eva02-large-tagger-v3 | `model.onnx` (1,26 GB), `selected_tags.csv` | tag | 10.861 satır: 4 rating, genel etiketler, karakterler | [ANIME ✔] "Trained on Danbooru images" | ONNX / safetensors | Apache-2.0 | En doğru WD v3; eşik P=R 0.5296 |
| WD SwinV2 v3 | https://huggingface.co/SmilingWolf/wd-swinv2-tagger-v3 | `model.onnx` (467 MB), `selected_tags.csv` | tag | aynı sözlük | [ANIME ✔] | ONNX | Apache-2.0 | Daha hızlı |
| WD ViT-L / ViT / ConvNeXt v3 | https://huggingface.co/SmilingWolf/wd-vit-large-tagger-v3 vb. | `model.onnx` | tag | aynı | [ANIME ✔] | ONNX | Apache-2.0 | |
| WD EVA02 2026 canary | https://huggingface.co/ashen-sensored/wd-eva02-tagger-2026-canary | `model.safetensors`, `selected_tags.csv` (16.473 etiket) | tag | v3 + 5.999 yeni etiket, Danbooru Mayıs 2026'ya kadar | [ANIME ✔] | safetensors (timm) | Apache-2.0 | En güncel, ama "canary" (deneysel); ONNX yok |
| PixAI Tagger v1.0 | https://huggingface.co/pixai-labs/pixai-tagger-v1.0 (ONNX: https://huggingface.co/nocturna/pixai-tagger-v1.0-onnx → `model.onnx`) | `config.json` (30.877 etiket) | tag | general, character, style, copyright, meta, rating:g/s/q/e | [ANIME ✔] ("anime images", veri kesimi Mayıs 2026) | transformers / ONNX FP16 (1008 px) | Apache-2.0 | Ağır (1008 px girdi). Yeni Danbooru adlarını kullanıyor: `see-through_clothes`, `topless_female` |
| PixAI v0.9 ONNX | https://huggingface.co/deepghs/pixai-tagger-v0.9-onnx | `model.onnx`, `selected_tags.csv` | tag | 13.461 etiket | [ANIME ✔] | ONNX | Apache-2.0 | Orijinal v0.9 repo gated |
| Camie Tagger v2 | https://huggingface.co/Camais03/camie-tagger-v2 | `camie-tagger-v2.onnx`, `camie-tagger-v2-metadata.json` | tag | 70k+ etiket | [ANIME ✔] danbooru-2024 | ONNX | **GPL-3.0** | Kapalı kaynakta kullanılamaz |
| animetimm taggers | https://huggingface.co/animetimm/mobilenetv3_large_150d.dbv4-full (diğerleri caformer_b36, eva02_large…) | `model.onnx`, `selected_tags.csv`, `thresholds.csv` | tag | dbv4 | [ANIME ✔] (ad: dbv4 = danbooru v4) | ONNX | **Repo gated**: README girişsiz okunamadı. Lisans doğrulanamadı | mobilenetv3 (117 MB) video için cazip; erişim şartı kontrol edilmeli |
| Anime censorship tagger | https://huggingface.co/Maltox/anime-censorship-tagger-mnv3-384 | `model.onnx` (17 MB) | cls | censored, bar, mosaic | [ANIME ✔] booru | ONNX | Apache-2.0 | Sansür çubuğu ya da mozaik varsa sahne zaten explicit demektir; ek kapı sinyali |
| AnimeInsSeg | https://huggingface.co/dreMaz/AnimeInstanceSegmentation | `rtmdetl_e60.ckpt`, `refine_last.ckpt`, `refine_f3loss.ckpt` | instance seg | karakter | [ANIME ✔] 100k+ görsellik AnimeIns veri seti (arXiv 2312.01943) | ckpt (mmdet RTMDet-L) | MIT (HF kartı). GitHub repoda lisans dosyası tespit edilmedi | Instance düzeyinde en iyi seçenek; mmcv/mmdet bağımlılığı ağır |
| AnimeInsSeg ONNX | https://huggingface.co/Faor-Mati/anime-character-segmentation | `anime_segmentor_rtmdet_e60_simplified.onnx`, `mask_refiner_isnetdis_refine_last_simplified.onnx` | instance seg | karakter | Dosya adları AnimeInsSeg ile birebir; **README yok** | ONNX | belirtilmemiş | Üçüncü taraf dönüşüm; kökeni doğrulanmalı, mümkünse kendiniz dönüştürün |
| anime-seg (ISNet) | https://huggingface.co/skytnt/anime-seg | `isnetis.onnx` (176 MB) | seg (tek ön plan) | foreground | [ANIME ✔] | ONNX | Apache-2.0 | **Instance ayırmıyor**: tüm karakterler tek maskede |
| ToonOut | https://huggingface.co/joelseytre/toonout | `birefnet_finetuned_toonout.pth` | seg (arka plan silme) | foreground | [ANIME ✔] 1.228 anime görseli (arXiv 2509.06839) | .pth | MIT, veri CC-BY 4.0 | Tek ön plan |
| BiRefNet Real_Anime | https://huggingface.co/Zarxrax/BiRefNet-Real_Anime | `BiRefNet-Real_Anime_lite_v1.pth` | seg | foreground | [ANIME ✔] "screenshots from actual anime videos" | .pth | MIT | Anime **video karesi** için özel eğitilmiş; KolaySansur'a uygun |
| AnimeSeg (parsing) | https://huggingface.co/suzukimain/AnimeSeg | `models/anime_seg_mask2former_v4.safetensors`, `…_v3…`, `models/anime_seg_dinov2_v2.safetensors` | semantik seg | background, skin, face, hair_main, eyes, eyebrows, nose, mouth, clothes, accessory | Repo ve README anime diyor; eğitim verisi belirtilmemiş | safetensors (Mask2Former) | **Lisans yok** (HF ve GitHub). Belirsiz | Açık ten maskesi için tek hazır seçenek; yazarla lisans konuşulmalı |
| Bingsu person seg | https://huggingface.co/Bingsu/adetailer | `person_yolov8m-seg.pt`, `person_yolov8s-seg.pt` | seg | person | [KARMA] COCO + AniSeg + skytnt anime-seg | .pt | Kart Apache-2.0, Ultralytics AGPL | |
| Bingsu face | aynı | `face_yolov8m.pt`, `face_yolov9c.pt` | det | face | [KARMA] anime Roboflow setleri + WIDER FACE | .pt | aynı | |
| Bingsu deepfashion2 | aynı | `deepfashion2_yolov8s-seg.pt` | seg | 13 kıyafet türü (shorts, skirt, sling_dress…) | [GERÇEK ✘] | .pt | | Anime'de kullanılmamalı |
| yolov8_animeface | https://huggingface.co/Fuyucchi/yolov8_animeface | `yolov8x6_animeface.pt` (195 MB) | det | face | [ANIME ✔] safebooru'dan 10 bin görsel | .pt | AGPL-3.0 | mAP50 0.953, ağır (x6, 1280 px) |
| Anime pose | https://huggingface.co/Stax124/anime-pose-detection-safetensors | `anime_pose_detection.safetensors` | det + keypoint | person + DWPose anahtar noktaları | Person kısmı deepghs [ANIME ✔], keypoint kısmı DWPose [GERÇEK] | safetensors | MIT + Apache | Kalça/uyluk bölgesini anahtar noktalardan tahmin etmek için olası bir yol |
| NudeNet (deepghs) | https://huggingface.co/deepghs/nudenet_onnx | `320n.onnx`, `nms-yolov8.onnx` | det | 18 NudeNet sınıfı | **[GERÇEK ✘]**: kart "ONNX models of notAI-tech/NudeNet" diyor; anime uyarlaması **değil** | ONNX | Apache (kart), orijinal AGPL-3.0 | Kullanılmamalı |
| Pakaho yolo26 nsfw | https://huggingface.co/Pakaho-q1/yolo26-nsfw-labels | `v2/yolo26s-nsfw_v2.onnx` | det | NudeNet tarzı 19 sınıf (BUTTOCKS_COVERED, BELLY_EXPOSED…) | [BELİRSİZ / büyük olasılıkla GERÇEK]: kartta anime geçmiyor; "photo organization" vurgusu | ONNX | AGPL-3.0 | Anime için kanıt yok |
| Felldude Yolo11 NSFW | https://huggingface.co/Felldude/Yolo11_NSFW_Small | `yolo_nsfw_s.pt` | det | person, breast, vulva, butt, male, penis, anal, vaginal, blowjob, handjob | [BELİRSİZ] | .pt | AGPL-3.0 | |
| EraX NSFW | https://huggingface.co/erax-ai/EraX-NSFW-V1.0 | | det | anus, make_love, nipple, penis, vagina | [BELİRSİZ] | | Apache-2.0 | |

### Civitai ADetailer modelleri (hepsi anime, hepsi giriş/token istiyor)

| Civitai ID | Ad | Dosya | Tip | Hedef | Anime kanıtı | Civitai ticari izni |
|---|---|---|---|---|---|---|
| 988420 | Women's Underwear Detection | `panties_seg_v3b.pt` (ayrıca `bra_seg_v1.pt`) | seg | panties, bra | "trained on anime-style images" | Image, RentCivit, Rent |
| 2861368 | Anime underwear detection | `underwear-anime.pt` (YOLO26m) | det | bra, panties, leotard, shorts ("revealing female clothes") | Adından ve açıklamadan anime | Image |
| 957701 | 2d belly (torso/stomach) | `belly_seg_v2.42_less_groin.zip` | seg | xiphoid'den kalça kemiğine karın | "illustration", gerçekte test edilmemiş | RentCivit, Rent |
| 989087 | 2d one-piece swimsuit | `one-piece_swimsuit_seg_v1.042.zip` | seg | tek parça yarış mayosu | "イラスト" (illüstrasyon) | RentCivit, Rent |
| 1087472 | 2d strapless_leotard | `strapless_leotard_v1.0.zip` | seg | omuzsuz leotard | 2D illüstrasyon | RentCivit, Rent |
| 1430949 | RFKTR Bottom Wear | `rfktr_bottom_wear_yolo11m_lite_v1.pt` | det | miniskirt, panties, shorts | Belirsiz (SD karakterleri) | Image, RentCivit |
| 1438127 | clothes detection (tops) | `female_clothes_top_seg.zip` | seg | üst giyim (bikini, iç çamaşırı, leotard dahil) | GameCG/ArtistCG | RentCivit |
| 1816953 | Female body detection | `female_body_seg_yolo26.pt` | seg | kadın gövdesi ("nude, bodysuit and other skimpy clothes") | GameCG/ArtistCG, gerçekte de çalışıyor | RentCivit |
| 2201851 | Person_female_detection | `person_female_seg.pt` | seg | kadın karakter | GameCG/manga/foto (karma) | RentCivit |
| 1394424 | Thighhigh Detection | `thighhighv5.pt` | seg | thighhighs | Belirsiz | Image, Rent |
| 897624 | Navel segmenter | `navel-v0.01-seg.zip` | seg | göbek deliği | "untested on realistic" | Image, Rent |
| 948634 | 2d armpit | `armpit_seg_v1.1.zip` | seg | koltuk altı | "illustration only" | RentCivit, Rent |
| 2785809 | Anime breasts detection | `breast-anime.pt` (YOLO26n) | det | göğüs (sutyen, leotard ve şeffaf kumaş altında dahil) | "100% anime/drawing" | Image |
| 2795759 | Anime pussy detection | `pussy-anime.pt` | det | | "100% anime" | Image |
| 1132590 | Nipple Adetailer for Anime Girls | `NippleAdetailer_seg_bbox.zip` | seg+det | meme ucu | anime | Sell dahil |
| 490259 | ADetailer Nipples | `adetailer_nipples_segm_v20.zip` | seg | meme ucu ve areola | belirsiz | Image |
| 1076050 | Anime Girl Face Segmentation | `99coins_anime_girl_face_m_seg.zip` | seg | **sadece kız** yüzleri | yaklaşık 500 anime görseli | Sell dahil |
| 2885760 | Yolo26s_Anime_Face_Bbox | `Yolo26s_Face_Bbox.pt` (HF: `index545/Yolo26s_Anime_Face_Bbox`) | det | face | deepghs anime face veri seti | Image, Rent |
| 2287275 | BreastBox | `BreastBox 3.2.pt` | det | göğüs | 3DCG ağırlıklı (karma) | Image, Rent |
| 1907453 | Female Crotch | `Doll_Parts_V1.pt` | det | kasık | "didn't train with any anime images" [GERÇEK ✘] | |

Tüm bu dosyalar için `https://civitai.com/api/download/models/<versionId>` adresi giriş yapmadan **HTTP 401** döndürüyor (3 örnekte doğrulandı). Uygulamaya gömmek için dosyaları elle indirip lisans durumunu her model için ayrıca yazara sormak gerekiyor.

---

## 3. Başlık başlık bulgular

### A. Anzhc envanteri

**HF `Anzhc/Anzhcs_YOLOs`** (lisans AGPL-3.0; 64 bin indirme; son güncelleme 2026-02-25). Dosyaların tam listesi:
- `Anzhc Breasts Seg v1 1024{n,s,m}.pt`
- `Anzhc Eyes -seg-hd.pt`
- `Anzhc Face -seg.pt` (2 sınıf: erkek, kadın; eski sürüm, verisi kayıp)
- `Anzhc Face seg {640,768,768MS,1024} v2 y8n.pt`
- `Anzhc Face seg 640 v3 y11n.pt`
- `Anzhc Face seg 640 v4 y11n.pt`
- `Anzhc HeadHair seg y8{n,m}.pt`
- `Anzhc Manga Panels -seg.pt`
- `Anzhcs Anime Score CLS v1.pt` (beğeni yüzdeliği sınıflandırıcı)
- `Anzhcs Breast size det cls v8 640 y11m.pt`
- `Anzhcs Drones v03 1024 y11n.pt`
- `Anzhcs ManFace v02 1024 y8n.pt` ve `Anzhcs WomanFace v05 1024 y8n.pt` (gerçek fotoğraf; anime için uygun değil)
- `Anzhcs-text-seg-v6-y11m.pt`, `Anzhcs-text-seg-v9-y11m.pt`

Anzhc'nin diğer HF repoları VAE, text encoder ve FairFace ırk sınıflandırıcısı. Hiçbiri tespit modeli değil. Yazarın ADetailer fork'u `Anzhc/aadetailer-reforge` (AGPL-3.0).

**Sonuç:** Anzhc'de butt, ass, hip, thigh, crotch, navel, underwear, swimsuit, person veya body modeli **yok**. Model kartı yazarın sipariş üzerine model eğittiğini söylüyor (Discord: anzhc). Yani bir popo/kalça modeli ısmarlamak mümkün.

### B. Popo, kasık, genital, meme ucu ve iç çamaşırı detektörleri (anime)

**Popo / kalça:**
- HF'de "butt" araması alakasız sonuçlar döndürdü.
- Civitai Detection kategorisinin tamamı API'den tarandı (84 model): "ass"/"butt" adlı bir anime ADetailer modeli **bulunamadı**.
- Tek anime-native popo/kalça kaynağı **booru_yolo** (`butt`, `ass`, `hip`, `belly`, `nopan`).
- `Felldude/Yolo11_NSFW_Small` modelinde de `butt` sınıfı var, ama alanı (domain) belirsiz.

**Meme ucu ve genital:**
- deepghs censor_detect (MIT kartı, ONNX)
- 01miku yolo26-seg (MIT kartı, ONNX)
- ntd11 v5 (Civitai)
- Crendagord'un anime modelleri (Civitai)
- booru_yolo `boob`, `sideb`, `nopan`, `ass`

**İç çamaşırı, mayo, leotard, alt giyim:** Yalnızca Civitai'de var (yukarıdaki tablo), giriş gerektiriyor ve lisansları yalnızca "Rent/Image" türünde.

**Karşılaştırma için gerçek fotoğraf modelleri** (kullanılmamalı): orijinal NudeNet (notAI-tech, AGPL-3.0), Bingsu deepfashion2, Pakaho yolo26 nsfw. Gerekçe alan farkı: arXiv 2504.11015, doğal görüntülerle eğitilmiş modellerin anime'de "perform poorly" olduğunu açıkça gösteriyor.

### C. deepghs / dghs-imgutils (MIT, https://github.com/deepghs/imgutils)

**`imgutils.detect`:**
- `booru_yolo` (aperveyev aynası)
- `censor` (nipple_f / penis / pussy)
- `eye`, `face`, `halfbody`, `hand`, `head`
- `nudenet`
- `person` (AniDet3)
- `text`, `similarity`, `visual`

**`imgutils.segment`:** Yalnızca `isnetis`, yani `skytnt/anime-seg` üzerinden tek ön plan maskesi. Instance segmentasyon yok.

**`imgutils.validate`:**
- `anime_dbrating` (4 sınıf), `anime_rating` (safe / r15 / r18)
- `nsfw` (nsfwjs tabanlı; drawings/hentai sınıfları var, ama genel amaçlı bir model)
- `safe_check` (`mf666/shit-checker`)
- `anime_real`, `anime_teen` (contentious / safe_teen / non_teen)
- `aicheck`, `completeness`, `portrait`, `furry`, `monochrome`, `bangumi_char`, `style_age`

**`imgutils.tagging`:** wd14 (SmilingWolf), mldanbooru, deepdanbooru, deepgelbooru, camie, pixai. Ek olarak bir `blacklist` modülü var.

**`deepghs/nudenet_onnx` doğrulaması:** Model kartı "ONNX models of notAI-tech/NudeNet" diyor. `imgutils/detect/nudenet.py` da aynı kaynağı belirtiyor. Bu bir anime uyarlaması **değil**, orijinal (gerçek fotoğraf) NudeNet 320n modelinin ONNX dönüşümü.

**Diğer:** `deepghs/yolo-face`, `deepghs/yolo-person` ve `deepghs/yolos` gerçek fotoğraf modelleri ("dghs-realutils"); anime için değil.

### D. Tagger'lar ve etiket doğrulaması

Etiketler WD v3 `selected_tags.csv` dosyasında arandı (10.861 satır, eva02/vit-large/swinv2/vit/convnext modellerinde aynı dosya, 308.468 bayt).

**Sözlükte VAR (parantez içinde Danbooru görsel sayısı):**
- **Rating:** general, sensitive, questionable, explicit
- **Çıplaklık:** nude, completely_nude, nipples, covered_nipples, areola_slip, nipple_slip, breasts_out, topless, topless_male, bare_pectorals, pussy, penis, partially_visible_vulva, censored, mosaic_censoring, convenient_censoring, steam_censor
- **Göğüs ve dekolte:** breasts, small/medium/large/huge_breasts, cleavage (848k), sideboob, underboob, breast_press, breast_focus, pectoral_cleavage
- **Popo, kalça, bacak:** ass (513k), ass_focus, butt_crack, hip_focus, bare_hips, thighs, thick_thighs, thigh_gap, bare_legs, spread_legs, groin, crotch, cameltoe, zettai_ryouiki, thighhighs, pantyhose
- **Omuz, kol, sırt, karın:** bare_shoulders (815k), bare_arms, bare_back, backless_outfit, off_shoulder, strapless, sleeveless, tank_top, crop_top, tube_top, midriff, navel (974k), stomach, covered_navel, abs
- **İç çamaşırı ve mayo:** panties, underwear, underwear_only, bra, sports_bra, lingerie, pantyshot (Danbooru'da tek kelime; `panty_shot` yok), upskirt, panty_peek, swimsuit, bikini, micro_bikini, string_bikini, side-tie_bikini_bottom, one-piece_swimsuit, school_swimsuit, competition_swimsuit, male_swimwear, swim_trunks, fundoshi, buruma
- **Dar kıyafet ve vücut hatları:** leotard, highleg, highleg_leotard, playboy_bunny, bodysuit, plugsuit, skin_tight, impossible_clothes, latex, spandex, tight_clothes, tight_shirt, tight_dress, tight_pants, bike_shorts, see-through (ve see-through_shirt, see-through_leotard, see-through_swimsuit, see-through_silhouette…), wet_clothes, wet
- **Kısa kıyafet:** miniskirt, microskirt, short_shorts, micro_shorts, dolphin_shorts, denim_shorts, short_dress
- **Sahne:** kiss, french_kiss, imminent_kiss, after_kiss, kissing_cheek, hug, hug_from_behind, mutual_hug, cuddling, couple, yuri, yaoi, lap_pillow, sitting_on_lap, straddling, girl_on_top, bed, on_bed, lying, bath, bathing, bathtub, bathroom, shared_bathing, mixed-sex_bathing, onsen, showering, shower_(place), towel, naked_towel, pool, beach, undressing, open_shirt, skirt_lift, dress_lift, shirt_lift, clothes_lift, from_below, from_behind, sexually_suggestive, sex, sweat, steam
- **Muhafazakâr kıyafet** ("güvenli" sinyali olarak): long_skirt, long_sleeves, pants, veil, head_scarf, hood

**Sözlükte YOK (yerine kullanılacak etiket):**

| Aranan | Yerine |
|---|---|
| `bare_thighs` | `thighs` + `bare_legs` |
| `panty_shot` | `pantyshot` |
| `shower_(action)` | `showering` |
| `fanservice`, `ecchi` | Danbooru etiketi değil; `rating:sensitive/questionable` + `sexually_suggestive` + `*_focus` |
| `shirtless` | `topless_male`, `bare_pectorals` |
| `thigh_focus` | `hip_focus` / `ass_focus` |
| `sling_bikini` | `slingshot_swimsuit` (sözlükte var) |
| `bunnysuit` | `playboy_bunny` |
| `hijab` | Bu sözlükte yok; `head_scarf` var. PixAI v1.0'da `hijab` var |

**Sürüm farkı:** PixAI v1.0 ve WD 2026 canary yeni Danbooru adlarını kullanıyor: `see-through` yerine `see-through_clothes`, `topless` yerine `topless_female` / `topless_male` / `topless_other`. PixAI v1.0'da rating `rating:g/s/q/e` biçiminde geliyor. Kod, etiket adlarını tagger sürümüne göre eşlemeli.

**Rating ile seviye eşlemesi (öneri):**

| Rating | Seviye 1 (müstehcenlik) | Seviye 2–3 | Aile/İslami mod |
|---|---|---|---|
| explicit | Sahneyi atla / tamamen karart | Atla | Atla |
| questionable | Bölge sansürü | Karakteri karart | Atla veya tüm kareyi blurla |
| sensitive | Geç | Bölge veya karakter sansürü | Karakteri karart (yüz ve eller hariç) |
| general | Geç | Etikete göre | Etikete göre (bare_shoulders, miniskirt vb.) |

Eşik önerileri: WD v3 için 0.35 (muhafazakâr; varsayılan P=R eşiği 0.53). Rating kapısı için dbrating'de `sensitive + questionable + explicit > 0.5`.

### E. Anime karakter segmentasyonu (instance)

- **CartoonSegmentation / AnimeInsSeg** (arXiv 2312.01943): 100k+ görsellik anime instance veri seti, RTMDet-L ve bir refine ağı. HF `dreMaz/AnimeInstanceSegmentation`, MIT. Çok karakteri **ayrı maskeler** olarak veren tek hazır anime modeli. Bağımlılıklar: mmdet 3.3 ve mmcv 2.1. Demo: HF Space `ljsabc/AnimeIns_CPU`.
- **skytnt/anime-seg (ISNet):** Tek bir ön plan maskesi veriyor, instance **ayırmıyor** (imgutils `segment` modülü de yalnızca bunu kullanıyor). Çözüm: deepghs person kutusu ile kırp, sonra ISNet çalıştır.
- **ToonOut** (BiRefNet ince ayarı, MIT) ve **Zarxrax BiRefNet-Real_Anime** (anime video kareleriyle eğitilmiş): kaliteli ön plan maskesi; yine kutu ile birlikte kullanılmalı.
- **Bingsu `person_yolov8*-seg`:** Anime ve COCO karışık; hızlı instance seg ama AGPL.
- **AkitoP/Anime-yolov8-seg** (CC-BY-SA-3.0, yolov8m-seg, karakter) ve **laowanglaowang/yolov11m_anime_Image_segmentation** (Head / Torso / Legs; val kümesi train ile aynı, yani metrikler güvenilmez): hobi kalitesinde.
- **SAM 2.1** (Apache-2.0; `onnx-community/sam2.1-hiera-*-ONNX`): kutu ile yönlendirildiğinde anime'de pratikte kullanılıyor. `DarrnB/censor-studio` adlı anime sansür aracı tam olarak "01miku tespiti + SAM2.1-small kesimi" yapıyor. Anime üzerinde SAM2 için yayımlanmış bir değerlendirme **bulunamadı**.
- **SAM 3:** Metinle yönlendirme destekliyor ("girl in swimsuit" gibi). Ancak lisansı "SAM License" ve HF'de manuel gated. Anime performansı belgelenmemiş.
- **OWLv2** (Apache) ve **Grounding DINO** (Apache): açık sözlüklü tespit; anime için yayımlanmış bir kanıt bulunamadı. Deneysel kabul edilmeli.
- **Parsing:** `suzukimain/AnimeSeg` Mask2Former modeli skin/face/hair/clothes sınıflarını veriyor (12 sınıf). Bu, aile modunda "yüz hariç açık ten" maskesini doğrudan sağlar. Lisans yok, eğitim verisi belgelenmemiş: kullanmadan önce yazarla konuşulmalı. arXiv 1503.06275 kural tabanlı anime ten tespitini inceliyor (eski).

### F. Yüz ve kafa tespiti (anime)

- deepghs `head_detect_v2.0_*` (F1 0.93; yv11 sürümleri ONNX olarak hazır) ve `face_detect_v1.4_*` (F1 0.95), MIT.
- Anzhc `Face seg 640 v4 y11n` (maske, karma veri) ve `HeadHair seg` (kafa ve saç maskesi).
- 99coins anime kız yüzü seg (Civitai; yalnızca kızları tespit ediyor, cinsiyet ayrımı için ilginç).
- `Fuyucchi/yolov8_animeface` (AGPL), `hysts/anime-face-detector` (MIT, mmdet + landmark), `zymk9/yolov5_anime` (GPL-3.0), `nagadomi/lbpcascade_animeface` (2018, eski), `grapeot/AnimeHeadDetector` (YOLOv3, 200 görsel, eski).
- Anime **yüz parsing**: yalnızca suzukimain/AnimeSeg (face, eyes, mouth, nose, eyebrows).
- Gerçek fotoğraf yüz detektörleri (InsightFace, ML Kit, `deepghs/yolo-face`) anime'de çalışmaz; grapeot'un notu da aynı yönde ("基本是啥都检测不出来", yani neredeyse hiçbir şey tespit edemiyor).

### G. Video

- Tespit modelleri kare başına çalışıyor. Hız referansı olarak Pakaho kartı, YOLO26s modelinde RTX 4060'ta 4,2 ms/kare (235 FPS, 640 px) bildiriyor. Bu kart gerçek fotoğraf modeline ait ama aynı mimari için iyi bir göstergedir.
- Önerilen yaklaşım:
  1. Sahne kesmelerini tespit et; her sahne için tagger ve rating'i birkaç ana karede çalıştır.
  2. Bölge detektörlerini 5–10 fps ile çalıştır, ara kareleri takiple doldur. ByteTrack/BoT-SORT kullanılabilir: `roboflow/supervision` (MIT) veya `NirAharon/BoT-SORT` (MIT). Ultralytics içindeki tracker AGPL.
  3. Maskeyi SAM 2.1 video predictor ile yay. Meta, nesne geçici olarak kaybolsa bile takibin sürdüğünü belirtiyor.
  4. Karar histerezisi: sansür aralığını önden ve arkadan birkaç kare genişlet (pre-roll), titremeyi önle.
- **Referans tasarım: Naqi** (`haithamassoli/NaqiHalalVideoFilter`, GPL-3.0). İki geçişli çalışıyor:
  - Geçiş 1 yalnızca decode ediyor; NSFW kapısını 5 fps, yüzleri 10 fps örnekliyor ve bir EDL (sansür aralıkları) çıkarıyor.
  - Geçiş 2 render ediyor.
  - Modelleri gerçek fotoğraf için (GantMan nsfw_model, InsightFace, YOLO11n-seg), yani **anime'de uygun değil**. Ama mimarisi KolaySansur için doğrudan örnek alınabilir.
- arXiv 2402.09883 (Lester): SAM + DeAOT ile animasyonda maske takibi, "excellent temporal consistency" bildiriyor.

### H. Hazır projeler

**Anime sansür:**
- `DarrnB/censor-studio` (MIT, Windows; 01miku + deepghs hand + SAM2.1). En yakın açık kaynak benzer proje, ama yalnızca görsel ve yalnızca müstehcenlik.
- `1756141021/civitai-post-splitter` (R-18 otomatik sansür).

**Ters yönde (sansür kaldırma) projeler:** `natethegreate/hent-AI` (MIT, Mask R-CNN ile çubuk/mozaik tespiti), DeepCreamPy, `Cec1c/Aletheia-Lens`. KolaySansur için yalnızca "sansür var mı" sinyali açısından ilgili; aynı iş için Maltox censorship tagger daha uygun.

**İslami / aile filtreleri:**
- **HaramBlur** (AGPL-3.0, 2,1k yıldız): vladmandic/human ile yüz ve cinsiyet tespiti, nsfwjs ile NSFW tespiti. İkisi de gerçek fotoğraf odaklı; anime karakterinde yüz ve cinsiyet tespiti güvenilmez.
- **Porda-AI** (AGPL-3.0): kendi YOLOv4 benzeri modeli (`pordav4x3.cfg` / `porda-*.weights`), erkek/kadın kişi kutusu; tüm ekran üzerinde çalışıyor.
- **NoHaram** (MIT): tarayıcı içinde kadın/erkek ayrımıyla blurlama ve NSFW engelleme.
- **HaramVeil** (GPL-3.0, Android): NudeNet v3.4.
- **Naqi** (GPL-3.0, video): yukarıda.
- **Tahir** (Chrome eklentisi, kapalı kaynak).
- **islamic-modesty-filter**, **zahava** (Ortodoks Yahudi tzniut sınıflandırıcısı; aynı problem alanı, kapalı model).

**Sonuç:** Bu projelerin **hiçbiri anime'ye özel değil**; hepsi gerçek insan modelleri kullanıyor. Kullanıcı arayüzü fikirleri (cinsiyet seçimi, katılık kaydırıcısı, "emin değilsen blurla", tüm kare modu, hover ile açma) KolaySansur'a uyarlanabilir.

**Çince arama** (二次元 NSFW 检测 / 自动打码): anime'ye özel açık bir model bulunamadı. Çıkanlar gerçek fotoğraf YOLO'ları (EraX, NSFW-API/NSFW_Segmentation) ve grapeot'un anime kafa detektörü.

### I. Lisans

- **Ultralytics** (`ultralytics/ultralytics`): AGPL-3.0. Lisans sayfası Enterprise lisansın gerektiği durumları sayıyor: "Any commercial product", "Proprietary / closed-source software", "Using custom-trained or fine-tuned YOLO models in a proprietary or commercial setting". Yani Anzhc, booru_yolo, deepghs YOLO'ları, 01miku ve Civitai modelleri, kart ne derse desin (MIT / Apache), Ultralytics'in yorumuna göre AGPL yükü taşıyor. ONNX'e dönüştürüp yalnızca ONNX Runtime (MIT) ile çalıştırmak hukuken gri bir alan. Bu bir hukuki görüş değil; ticari dağıtımdan önce bir hukukçuya danışılmalı.
- **Pratik öneri:** KolaySansur'u **AGPL-3.0 açık kaynak** yayınlamak bu sorunun tamamını ortadan kaldırır.
- **Kapalı kaynak gerekiyorsa:**
  - Apache/MIT mimariler var: RT-DETR, RF-DETR, D-FINE, YOLOX (Apache-2.0), MultimediaTechLab/YOLO (MIT; YOLOv9/v7), mmdetection (Apache).
  - Ancak bu mimarilerde **anime ağırlığı yok**. Kendi eğitimini yapamayan biri için tek temiz yol, Ultralytics dışı modellerle sınırlı kalmak:
    - Tagger'lar (WD v3 Apache-2.0, PixAI Apache-2.0)
    - dbrating
    - AnimeInsSeg (mmdet RTMDet, MIT)
    - skytnt anime-seg (Apache)
    - ToonOut ve BiRefNet (MIT)
    - SAM 2.1 (Apache)
    - hysts anime-face-detector (MIT)
  - Bu kombinasyonla bölge tespiti yerine **karakter bazlı karartma** yapılır (bkz. §5).
- **Diğer kısıtlar:**
  - Camie tagger GPL-3.0.
  - SAM 3 "SAM License" ve gated.
  - booru_yolo GitHub reposunda lisans yok; teknik olarak tüm hakları saklı.
  - Civitai modelleri genellikle yalnızca "Image/Rent" izni veriyor, "Sell" izni yok (istisnalar: 1132590 ve 1076050).
  - animetimm repoları gated.
  - suzukimain/AnimeSeg lisanssız.

---

## 4. Seviye → model / sınıf / etiket / eşik eşlemesi

"B" = bölge karartma (maske), "K" = karakter karartma (karakter maskesi eksi kafa), "S" = sahne (tüm kareyi blurla veya atla).

| Seviye | Tetikleyici | Model ve sınıf | Tag (WD v3) | Eşik (öneri) | Eylem |
|---|---|---|---|---|---|
| **1: Çıplaklık / müstehcenlik** | Meme ucu, genital, anüs açık | deepghs censor `nipple_f`, `penis`, `pussy`; 01miku tüm sınıflar (yüz hariç); booru_yolo `boob`, `sideb`, `nopan`, `ass`, `sprd`, `vsprd`; booru_yolo pp* | nude, completely_nude, nipples, pussy, penis, topless, breasts_out, areola_slip, nipple_slip, partially_visible_vulva, sex | det 0.25 (censor v1.0_s eşiği 0.238), 01miku 0.25–0.4; tag 0.35 | B; rating explicit ise S |
| **2: Dekolte, açık bacak/kalça, mayo ve iç çamaşırı** | Göğüs, popo veya bacak açıkta ya da ön planda | Anzhc Breasts Seg (maske), Breast size ≥ "large"; booru_yolo `bust` + tag cleavage, `butt`, `hip`, `belly`, `split`, `vsplt`, `jacko`, `jackx`; Civitai panties, bra, underwear, swimsuit | cleavage, sideboob, underboob, ass, ass_focus, butt_crack, thighs, thick_thighs, spread_legs, panties, pantyshot, upskirt, bra, underwear_only, lingerie, swimsuit, bikini, micro_bikini, one-piece_swimsuit, school_swimsuit, cameltoe, groin, midriff + navel, miniskirt, microskirt, short_shorts | det 0.35; tag 0.35 | B (göğüs/popo maskesi), çoklu tetikte K |
| **3: Ten görünmese de vücut hatları** | Dar ve parlak kıyafet | Hazır anime detektörü yok. Civitai leotard, one-piece_swimsuit ve female_body_seg kısmen karşılıyor | skin_tight, bodysuit, plugsuit, leotard, highleg_leotard, playboy_bunny, latex, spandex, tight_clothes, tight_dress, tight_pants, bike_shorts, impossible_clothes, covered_nipples, see-through(_clothes), see-through_silhouette, wet_clothes, breast_press, pantylines | tag 0.30 | K (karakter maskesi; yüz hariç) |
| **4: Sahne** | Fan service açısı, ecchi an | Rating `sensitive` ve üstü | from_below + (skirt / pantyshot / ass), ass_focus, hip_focus, breast_focus, sexually_suggestive, skirt_lift, clothes_lift, undressing | dbrating sensitive > 0.5 | S (blur) |

### 4.1 Seviye: İslami / aile modu

İki alt mod önerilir: **Kadın karakterler (sıkı)** ve **Erkek karakterler (diz ile göbek arası + üstsüzlük)**.

Cinsiyet ipucu:
- Tagger çıktısı: `1girl`/`1boy`, `male_focus`, `multiple_girls`.
- Karakter kırpımı üzerinde tagger: `1girl` ise kadın.
- 99coins "anime girl face seg" yalnızca kızları yakaladığı için ek bir sinyal olabilir.
- RamRom `yolov8m_crop-anime-characters` boy/girl sınıfları veriyor, ama kartı "often mistakes a male for a female" diyor.
- Hazır ve güvenilir bir anime cinsiyet detektörü **yok**. Emin olunamayan karakterde "kadın" varsayımıyla davranmak NoHaram'ın varsayılanıyla aynı.

#### Karakter düzeyi (kadın karakter)

| Durum | Kanıt (model / sınıf / tag) | Karar |
|---|---|---|
| Omuz veya kol açık | bare_shoulders, off_shoulder, strapless, sleeveless, bare_arms, tank_top, tube_top, backless_outfit, bare_back; booru_yolo `shld` | **K: karakter maskesinden yüz ve eller hariç her yeri kapat.** Alternatif "bölge" modu: AnimeSeg `skin` eksi `face` maskesi |
| Bacak veya uyluk açık, kısa etek, şort | bare_legs, thighs, zettai_ryouiki, miniskirt, microskirt, short_shorts, micro_shorts, shorts, short_dress, pleated_skirt + thighs; booru_yolo `hip` | K |
| Karın, göbek | midriff, navel, stomach, crop_top, covered_navel; booru_yolo `belly`; Civitai belly_seg | K |
| Dekolte | cleavage, sideboob, underboob; Anzhc Breasts Seg | K |
| Mayo, bikini, iç çamaşırı | swimsuit, bikini, school_swimsuit, competition_swimsuit, underwear, panties, bra, lingerie, towel, naked_towel | K; yanında onsen veya bath varsa S |
| Dar ve hatları belli eden kıyafet | skin_tight, bodysuit, leotard, latex, spandex, tight_*, bike_shorts, plugsuit, impossible_clothes, covered_nipples | K |
| Şeffaf veya ıslak kumaş | see-through*, wet_clothes, wet | K |
| Çıplaklık | Seviye 1 sınıfları | S (kareyi atla veya tamamen blurla) |
| "Güvenli" sinyal (yanlış alarmı azaltmak için) | long_sleeves + (long_skirt veya pants) + head_scarf / veil / hood, ve yukarıdakilerin hiçbiri yok | Geç |

Kullanıcıya iki seçenek sunulabilir:
- **(a) Katı:** Her kadın karakter yüz ve eller hariç kapatılır (HaramBlur'un "kadınları blurla" moduna denk). Yalnızca karakter seg + kafa + el tespiti gerekir; tagger gerekmez. En sağlam ve en ucuz yol.
- **(b) Tesettür ölçüsü:** Yukarıdaki etiketlerden biri tetiklenirse karakter kapatılır.

#### Karakter düzeyi (erkek karakter)

| Durum | Kanıt | Karar |
|---|---|---|
| Üstsüz | topless_male, bare_pectorals, pectorals, abs, shirtless karşılığı | K (göğüs ve gövde) veya yalnızca gövde bölgesi |
| Diz ile göbek arası açık | male_swimwear, swim_trunks, fundoshi, underwear, bulge; booru_yolo `belly` / `butt` / `nopan` | B (booru_yolo `belly` ve `butt` kutusu ∩ karakter maskesi) veya K |
| Kısa şort | shorts + bare_legs | Ayarlanabilir (varsayılan: geç) |

#### Sahne düzeyi

| Sahne | Tag | Karar |
|---|---|---|
| Öpüşme | kiss, french_kiss, imminent_kiss, after_kiss, kissing_cheek, kissing_neck | S (blur veya sahneyi atla) |
| Sarılma, yakın temas | hug, hug_from_behind, mutual_hug, cuddling, couple, lap_pillow, sitting_on_lap, straddling, girl_on_top, yuri, yaoi | S (ayarlanabilir; hug için eşik 0.5) |
| Yatak, banyo, duş, kaplıca | bed + (lying veya on_bed) + bir karakter etiketi, bath, bathing, bathtub, bathroom, showering, onsen, shared_bathing, mixed-sex_bathing, towel, naked_towel, steam | S |
| Fan service açıları | pantyshot, upskirt, from_below + skirt, ass_focus, hip_focus, breast_focus, panty_peek, skirt_lift, dress_lift, clothes_lift, undressing | S |
| "Ecchi" anı | dbrating `sensitive` + (sexually_suggestive veya yukarıdakilerden biri), dbrating `questionable` / `explicit` | S |
| Havuz veya plaj | pool, beach + swimsuit / bikini | S veya K |
| Sansür çubuğu ya da mozaik görünüyor | Maltox `censored` | S |

Not: Sahne etiketleri tüm karede çalıştırılmalı. Karakter etiketleri ise karakter kırpımında çalıştırılmalı; böylece bir karakterin dekoltesi bütün sahneyi değil yalnız o karakteri tetikler.

**VLM ve zero-shot yaklaşımları** (sahne düzeyi; yavaş ama esnek):
- **ToriiGate-0.5** (`Minthy/ToriiGate-0.5`, MIT, Qwen3.5-4B tabanı): anime ve NSFW sanat üzerinde caption eğitimi almış. "Sahnede öpüşme veya yakın temas var mı?" gibi sorular için anime-native ilk VLM adayı. GGUF sürümleri mevcut.
- **JoyCaption beta-one** (`fancyfeast/llama-joycaption-beta-one-hf-llava`): anime/NSFW caption üretebiliyor; Llama lisansı.
- **Florence-2 PromptGen v2.0** (`MiaoshouAI/Florence-2-base-PromptGen-v2.0`, MIT): Danbooru tarzı etiket ve caption üretiyor, küçük model.
- **Qwen3-VL-2B-Instruct:** genel amaçlı, anime kanıtı yok.
- **ShieldGemma-2-4b** (gated, Gemma lisansı) ve **LlavaGuard-v1.2** güvenlik sınıflandırıcıları: gerçek fotoğraf politikası için tasarlanmış, anime kanıtı yok.
- **CLIP / SigLIP zero-shot:** `OysterQAQ/DanbooruCLIP` (CLIP ViT-L/14 danbooru2021 ve pixiv ince ayarı, lisans belirtilmemiş) anime-uyumlu zero-shot için tek doğrulanan seçenek. `google/siglip2-*` genel amaçlı. `animetimm/vit_giantopt_patch16_siglip_384.dbv4-full` gated.
- **Tavsiye:** Tagger birincil karar mekanizması olsun. VLM yalnızca sahne başına bir ana karede, belirsiz durumlarda hakem olarak kullanılsın.

---

## 5. Boşluklar ve en ucuz telafi yolları

| Boşluk | Durum | En ucuz telafi |
|---|---|---|
| Anime popo/kalça/uyluk **maskesi** | Yok. Yalnızca booru_yolo kutusu var | booru_yolo kutusu ∩ karakter maskesi (AnimeInsSeg / ISNet / SAM2.1). İsterseniz Anzhc'ye sipariş verilebilir |
| Omuz, kol, bacak "açık ten" detektörü | Yok (NudeNet tarzı anime modeli yok) | AnimeSeg `skin` sınıfı (lisans sorulmalı) veya **tagger + karakter seg ile karakter bazlı karartma** |
| Dar kıyafet / vücut hatları | Detektör yok | Tagger (skin_tight, bodysuit, leotard, latex…) + karakter karartma |
| Güvenilir anime cinsiyet ayrımı | Yok | Karakter kırpımında tagger (1girl/1boy, male_focus); emin değilse kadın say |
| Sahne (öpüşme, sarılma, banyo) detektörü | Ayrı bir model yok | WD v3 / PixAI etiketleri (tümü sözlükte var) + dbrating; belirsizse ToriiGate |
| Anime için Ultralytics olmayan (MIT/Apache) bölge detektörü | Yok | Kapalı kaynak gerekiyorsa yalnızca karakter düzeyinde karartma; ya da AGPL açık kaynak |
| Anime video zamansal tutarlılık değerlendirmesi | Yayımlanmış bir benchmark bulunamadı | Takip (supervision ByteTrack) + histerezis + SAM2.1 video; kendi test setinizle ölçün |
| Civitai modellerinin otomatik indirilmesi | 401 (giriş gerekiyor) | Elle indirip lisansı yazarla netleştirin; ya da yalnızca HF modelleriyle ilerleyin |

**Önerilen minimum yapılabilir sürüm (aile modu, eğitimsiz):** `anime_dbrating` (5 fps) + WD swinv2 v3 (sahne başına ana kare ve karakter kırpımları) + `anime_person_detection` → ISNet/ToonOut kırpım maskesi (ya da AnimeInsSeg) + `head_detect_v2.0` ve `hand_detect_v1.0` ile hariç tutma + ByteTrack. Bu yapı Seviye 3 ve İslami karakter modunu tamamen kapsar. Bölge detektörleri (Anzhc, booru_yolo, censor, 01miku) yalnızca "bölge modu" (daha az karartma) isteyen seviyeler için gerekli.

---

## 6. Kaynaklar (ziyaret edilen URL'ler, numaralı)

Not: Listede HF/GitHub/arXiv API sorgu URL'leri de var (arama ve dosya listesi). Bunların her biri bir sonuç listesini döndürdü ve okundu. JavaScript challenge, 404 veya erişim engeli nedeniyle içeriği okunamayan adresler listeden çıkarıldı (Reddit arama, addons.mozilla.org, Roboflow Universe, sievedata).

1. https://huggingface.co/api/models/Anzhc/Anzhcs_YOLOs/tree/main?recursive=true
2. https://huggingface.co/Anzhc/Anzhcs_YOLOs/raw/main/README.md
3. https://huggingface.co/api/models/Anzhc/Anzhcs_YOLOs
4. https://huggingface.co/api/models?author=Anzhc&limit=500
5. https://huggingface.co/api/models?author=deepghs&limit=500
6. https://huggingface.co/api/models?author=Bingsu&limit=500
7. https://huggingface.co/api/models/deepghs/anime_censor_detection/tree/main?recursive=true
8. https://huggingface.co/api/models/deepghs/nudenet_onnx/tree/main?recursive=true
9. https://huggingface.co/api/models/deepghs/booru_yolo/tree/main?recursive=true
10. https://huggingface.co/api/models/deepghs/anime_person_detection/tree/main?recursive=true
11. https://huggingface.co/api/models/deepghs/anime_head_detection/tree/main?recursive=true
12. https://huggingface.co/api/models/deepghs/anime_face_detection/tree/main?recursive=true
13. https://huggingface.co/deepghs/anime_censor_detection/raw/main/README.md
14. https://huggingface.co/deepghs/nudenet_onnx/raw/main/README.md
15. https://huggingface.co/deepghs/booru_yolo/raw/main/README.md
16. https://huggingface.co/deepghs/anime_censor_detection/raw/main/censor_detect_v1.0_n/labels.json
17. https://huggingface.co/deepghs/anime_censor_detection/raw/main/censor_detect_v0.10_s/labels.json
18. https://huggingface.co/deepghs/anime_censor_detection/raw/main/censor_detect_v0.10_s/threshold.json
19. https://huggingface.co/deepghs/booru_yolo/raw/main/models.json
20. https://raw.githubusercontent.com/aperveyev/booru_yolo/main/README.md
21. https://api.github.com/repos/aperveyev/booru_yolo
22. https://raw.githubusercontent.com/aperveyev/booru_yolo/main/models/README.md
23. https://api.github.com/repos/aperveyev/booru_yolo/git/trees/main?recursive=1
24. https://civitai.com/api/v1/models?types=Detection&query=ass&limit=50&nsfw=true
25. https://civitai.com/api/v1/models?types=Detection&query=butt&limit=50&nsfw=true
26. https://civitai.com/api/v1/models?types=Detection&query=nsfw&limit=50&nsfw=true
27. https://civitai.com/api/v1/models?types=Detection&query=nipple&limit=50&nsfw=true
28. https://civitai.com/api/v1/models?types=Detection&query=pussy&limit=50&nsfw=true
29. https://civitai.com/api/v1/models?types=Detection&query=breast&limit=50&nsfw=true
30. https://civitai.com/api/v1/models?types=Detection&query=thigh&limit=50&nsfw=true
31. https://civitai.com/api/v1/models?types=Detection&query=anime&limit=50&nsfw=true
32. https://civitai.com/api/v1/models?types=Detection&query=crotch&limit=50&nsfw=true
33. https://civitai.com/api/v1/models?types=Detection&query=panties&limit=50&nsfw=true
34. https://civitai.com/api/v1/models?types=Detection&query=swimsuit&limit=50&nsfw=true
35. https://civitai.com/api/v1/models?types=Detection&query=navel&limit=50&nsfw=true
36. https://civitai.com/api/v1/models?types=Detection&query=cleavage&limit=50&nsfw=true
37. https://civitai.com/api/v1/models?types=Detection&query=body&limit=50&nsfw=true
38. https://civitai.com/api/v1/models?types=Detection&query=person&limit=50&nsfw=true
39. https://civitai.com/api/v1/models?types=Detection&limit=100&nsfw=true&sort=Most%20Downloaded
40. https://civitai.com/models/1313556
41. https://civitai.com/models/2619511
42. https://civitai.com/models/957701
43. https://civitai.com/models/988420
44. https://civitai.com/models/2861368
45. https://civitai.com/models/1816953
46. https://civitai.com/models/2201851
47. https://civitai.com/models/1438127
48. https://civitai.com/models/1430949
49. https://civitai.com/models/989087
50. https://civitai.com/models/1087472
51. https://civitai.com/models/897624
52. https://civitai.com/models/1394424
53. https://civitai.com/models/1132590
54. https://civitai.com/models/2785809
55. https://civitai.com/models/2795759
56. https://civitai.com/models/948634
57. https://civitai.com/models/1076050
58. https://civitai.com/models/2885760
59. https://civitai.com/models/1907453
60. https://civitai.com/models/2014234
61. https://civitai.com/models/1308310
62. https://civitai.com/models/2287275
63. https://civitai.com/models/490259
64. https://civitai.com/api/download/models/2350456
65. https://civitai.com/api/download/models/1660842
66. https://civitai.com/api/download/models/1114648
67. https://huggingface.co/api/models?search=anime%20nsfw&limit=40&sort=downloads
68. https://huggingface.co/api/models?search=nsfw%20yolo&limit=40&sort=downloads
69. https://huggingface.co/api/models?search=adetailer&limit=40&sort=downloads
70. https://huggingface.co/api/models?search=anime%20segmentation&limit=40&sort=downloads
71. https://huggingface.co/api/models?search=anime%20person&limit=40&sort=downloads
72. https://huggingface.co/api/models?search=anime%20face&limit=40&sort=downloads
73. https://huggingface.co/api/models?search=booru&limit=40&sort=downloads
74. https://huggingface.co/api/models?search=anime%20yolo&limit=40&sort=downloads
75. https://huggingface.co/api/models?search=butt&limit=40&sort=downloads
76. https://huggingface.co/api/models?search=ass%20detection&limit=40&sort=downloads
77. https://huggingface.co/api/models?search=anime%20censor&limit=40&sort=downloads
78. https://huggingface.co/api/models?search=hentai&limit=40&sort=downloads
79. https://huggingface.co/api/models?search=nsfw%20detection&limit=40&sort=downloads
80. https://huggingface.co/api/models?search=anime-seg&limit=40&sort=downloads
81. https://huggingface.co/api/models?search=anime%20instance&limit=40&sort=downloads
82. https://huggingface.co/api/models?search=breast&limit=40&sort=downloads
83. https://huggingface.co/api/models?search=nudity&limit=40&sort=downloads
84. https://huggingface.co/api/models?search=cleavage&limit=40&sort=downloads
85. https://huggingface.co/api/models?search=swimsuit&limit=40&sort=downloads
86. https://huggingface.co/api/models?search=manga&limit=40&sort=downloads
87. https://huggingface.co/api/models/01miku/anime-nsfw-segm-yolo26/tree/main?recursive=true
88. https://huggingface.co/01miku/anime-nsfw-segm-yolo26/raw/main/README.md
89. https://huggingface.co/api/models/Pakaho-q1/yolo26-nsfw-labels/tree/main?recursive=true
90. https://huggingface.co/Pakaho-q1/yolo26-nsfw-labels/raw/main/README.md
91. https://huggingface.co/api/models/herpaderpapotato/nsfw-identification-yolo10m/tree/main?recursive=true
92. https://huggingface.co/herpaderpapotato/nsfw-identification-yolo10m/raw/main/README.md
93. https://huggingface.co/api/models/Felldude/Yolo11_NSFW_Small/tree/main?recursive=true
94. https://huggingface.co/Felldude/Yolo11_NSFW_Small/raw/main/README.md
95. https://huggingface.co/api/models/Ralph998/nsfw_yolo_segm/tree/main?recursive=true
96. https://huggingface.co/Ralph998/nsfw_yolo_segm/raw/main/README.md
97. https://huggingface.co/api/models/thatsca145/nsfw_yolos/tree/main?recursive=true
98. https://huggingface.co/thatsca145/nsfw_yolos/raw/main/README.md
99. https://huggingface.co/api/models/AI-Tsumu-OFC/ai_tsumu-nsfw-yolo/tree/main?recursive=true
100. https://huggingface.co/AI-Tsumu-OFC/ai_tsumu-nsfw-yolo/raw/main/README.md
101. https://huggingface.co/api/models/DanielMarius/dms-erax-nsfw-yolo11m/tree/main?recursive=true
102. https://huggingface.co/DanielMarius/dms-erax-nsfw-yolo11m/raw/main/README.md
103. https://huggingface.co/api/models/Bingsu/adetailer/tree/main?recursive=true
104. https://huggingface.co/Bingsu/adetailer/raw/main/README.md
105. https://huggingface.co/Pakaho-q1/yolo26-nsfw-labels/raw/main/v1.3/data.yaml
106. https://api.github.com/repos/deepghs/imgutils/git/trees/main?recursive=1
107. https://api.github.com/repos/deepghs/imgutils
108. https://raw.githubusercontent.com/deepghs/imgutils/main/imgutils/detect/censor.py
109. https://raw.githubusercontent.com/deepghs/imgutils/main/imgutils/detect/nudenet.py
110. https://raw.githubusercontent.com/deepghs/imgutils/main/imgutils/detect/booru_yolo.py
111. https://raw.githubusercontent.com/deepghs/imgutils/main/imgutils/detect/person.py
112. https://raw.githubusercontent.com/deepghs/imgutils/main/imgutils/segment/isnetis.py
113. https://raw.githubusercontent.com/deepghs/imgutils/main/imgutils/validate/nsfw.py
114. https://raw.githubusercontent.com/deepghs/imgutils/main/imgutils/validate/rating.py
115. https://raw.githubusercontent.com/deepghs/imgutils/main/imgutils/validate/dbrating.py
116. https://raw.githubusercontent.com/deepghs/imgutils/main/imgutils/validate/safe.py
117. https://raw.githubusercontent.com/deepghs/imgutils/main/imgutils/validate/real.py
118. https://raw.githubusercontent.com/deepghs/imgutils/main/imgutils/validate/teen.py
119. https://huggingface.co/datasets/deepghs/anime_censor_detection/raw/main/README.md
120. https://huggingface.co/deepghs/anime_head_detection/raw/main/README.md
121. https://huggingface.co/deepghs/anime_face_detection/raw/main/README.md
122. https://huggingface.co/api/models/deepghs/anime_dbrating/tree/main?recursive=true
123. https://huggingface.co/api/models/deepghs/anime_rating/tree/main?recursive=true
124. https://huggingface.co/api/models/deepghs/anime_halfbody_detection/tree/main?recursive=true
125. https://huggingface.co/api/models/deepghs/anime_hand_detection/tree/main?recursive=true
126. https://huggingface.co/api/models/deepghs/anime_eye_detection/tree/main?recursive=true
127. https://huggingface.co/deepghs/yolos/raw/main/README.md
128. https://huggingface.co/api/models/deepghs/yolos/tree/main?recursive=true
129. https://huggingface.co/deepghs/yolo-face/raw/main/README.md
130. https://huggingface.co/api/models/deepghs/yolo-face/tree/main?recursive=true
131. https://huggingface.co/deepghs/yolo-person/raw/main/README.md
132. https://huggingface.co/api/models/deepghs/yolo-person/tree/main?recursive=true
133. https://huggingface.co/api/models/SmilingWolf/wd-eva02-large-tagger-v3/tree/main?recursive=true
134. https://huggingface.co/api/models/SmilingWolf/wd-vit-large-tagger-v3/tree/main?recursive=true
135. https://huggingface.co/api/models/SmilingWolf/wd-swinv2-tagger-v3/tree/main?recursive=true
136. https://huggingface.co/api/models/SmilingWolf/wd-vit-tagger-v3/tree/main?recursive=true
137. https://huggingface.co/api/models/SmilingWolf/wd-convnext-tagger-v3/tree/main?recursive=true
138. https://huggingface.co/SmilingWolf/wd-eva02-large-tagger-v3/resolve/main/selected_tags.csv
139. https://huggingface.co/SmilingWolf/wd-eva02-large-tagger-v3/raw/main/README.md
140. https://huggingface.co/api/models/pixai-labs/pixai-tagger-v0.9/tree/main?recursive=true
141. https://huggingface.co/pixai-labs/pixai-tagger-v0.9/raw/main/README.md
142. https://huggingface.co/api/models/deepghs/pixai-tagger-v0.9-onnx/tree/main?recursive=true
143. https://huggingface.co/deepghs/pixai-tagger-v0.9-onnx/raw/main/README.md
144. https://huggingface.co/api/models/Camais03/camie-tagger-v2/tree/main?recursive=true
145. https://huggingface.co/Camais03/camie-tagger-v2/raw/main/README.md
146. https://huggingface.co/api/models/Camais03/camie-tagger/tree/main?recursive=true
147. https://huggingface.co/Camais03/camie-tagger/raw/main/README.md
148. https://huggingface.co/api/models/deepghs/camie_tagger_onnx/tree/main?recursive=true
149. https://huggingface.co/deepghs/camie_tagger_onnx/raw/main/README.md
150. https://huggingface.co/deepghs/pixai-tagger-v0.9-onnx/resolve/main/selected_tags.csv
151. https://huggingface.co/api/models?search=pixai%20tagger&limit=15&sort=downloads
152. https://huggingface.co/api/models?search=wd%20tagger&limit=15&sort=downloads
153. https://huggingface.co/api/models?search=tagger%20v3&limit=15&sort=downloads
154. https://huggingface.co/api/models?search=danbooru%20tagger&limit=15&sort=downloads
155. https://huggingface.co/api/models?search=z3d&limit=15&sort=downloads
156. https://huggingface.co/api/models?search=e621%20tagger&limit=15&sort=downloads
157. https://huggingface.co/api/models?search=anime%20tagger&limit=15&sort=downloads
158. https://huggingface.co/api/models/pixai-labs/pixai-tagger-v1.0/tree/main?recursive=true
159. https://huggingface.co/pixai-labs/pixai-tagger-v1.0/raw/main/README.md
160. https://huggingface.co/api/models/ashen-sensored/wd-eva02-tagger-2026-canary/tree/main?recursive=true
161. https://huggingface.co/ashen-sensored/wd-eva02-tagger-2026-canary/raw/main/README.md
162. https://huggingface.co/api/models/Maltox/anime-censorship-tagger-mnv3-384/tree/main?recursive=true
163. https://huggingface.co/Maltox/anime-censorship-tagger-mnv3-384/raw/main/README.md
164. https://huggingface.co/api/models/toynya/Z3D-E621-Convnext/tree/main?recursive=true
165. https://huggingface.co/toynya/Z3D-E621-Convnext/raw/main/README.md
166. https://huggingface.co/api/models/nocturna/pixai-tagger-v1.0-onnx/tree/main?recursive=true
167. https://huggingface.co/nocturna/pixai-tagger-v1.0-onnx/raw/main/README.md
168. https://huggingface.co/pixai-labs/pixai-tagger-v1.0/resolve/main/config.json
169. https://huggingface.co/ashen-sensored/wd-eva02-tagger-2026-canary/resolve/main/selected_tags.csv
170. https://huggingface.co/api/models/skytnt/anime-seg/tree/main?recursive=true
171. https://huggingface.co/skytnt/anime-seg/raw/main/README.md
172. https://huggingface.co/api/models/dreMaz/AnimeInstanceSegmentation/tree/main?recursive=true
173. https://huggingface.co/dreMaz/AnimeInstanceSegmentation/raw/main/README.md
174. https://huggingface.co/api/models/AkitoP/Anime-yolov8-seg/tree/main?recursive=true
175. https://huggingface.co/AkitoP/Anime-yolov8-seg/raw/main/README.md
176. https://huggingface.co/api/models/laowanglaowang/yolov11m_anime_Image_segmentation/tree/main?recursive=true
177. https://huggingface.co/laowanglaowang/yolov11m_anime_Image_segmentation/raw/main/README.md
178. https://huggingface.co/api/models/RamRom/yolov8m_crop-anime-characters/tree/main?recursive=true
179. https://huggingface.co/RamRom/yolov8m_crop-anime-characters/raw/main/README.md
180. https://huggingface.co/api/models/Faor-Mati/anime-character-segmentation/tree/main?recursive=true
181. https://huggingface.co/Faor-Mati/anime-character-segmentation/raw/main/README.md
182. https://huggingface.co/api/models/suzukimain/AnimeSeg/tree/main?recursive=true
183. https://huggingface.co/suzukimain/AnimeSeg/raw/main/README.md
184. https://huggingface.co/laowanglaowang/yolov11m_anime_Image_segmentation/raw/main/anime_parts.yaml
185. https://huggingface.co/suzukimain/AnimeSeg/raw/main/config.json
186. https://raw.githubusercontent.com/suzukimain/AnimeSeg/main/README.md
187. https://api.github.com/repos/suzukimain/AnimeSeg
188. https://api.github.com/repos/CartoonSegmentation/CartoonSegmentation
189. https://api.github.com/repos/SkyTNT/anime-segmentation
190. https://raw.githubusercontent.com/CartoonSegmentation/CartoonSegmentation/main/README.md
191. https://api.github.com/repos/CartoonSegmentation/CartoonSegmentation/readme
192. https://api.github.com/repos/CartoonSegmentation/CartoonSegmentation/contents
193. https://export.arxiv.org/api/query?search_query=all:anime+AND+all:segmentation&max_results=10&sortBy=relevance
194. https://export.arxiv.org/api/query?search_query=all:anime+AND+all:detection&max_results=10&sortBy=relevance
195. https://export.arxiv.org/api/query?search_query=all:cartoon+AND+all:instance+AND+all:segmentation&max_results=10&sortBy=relevance
196. https://export.arxiv.org/api/query?search_query=all:anime+AND+all:NSFW&max_results=10&sortBy=relevance
197. https://export.arxiv.org/api/query?search_query=all:anime+AND+all:tagging&max_results=10&sortBy=relevance
198. https://export.arxiv.org/api/query?search_query=all:anime+AND+abs:segment+AND+abs:anything&max_results=10&sortBy=relevance
199. https://export.arxiv.org/api/query?search_query=all:manga+AND+all:segmentation&max_results=10&sortBy=relevance
200. https://export.arxiv.org/api/query?search_query=all:anime+AND+all:parsing&max_results=10&sortBy=relevance
201. https://export.arxiv.org/api/query?search_query=all:cartoon+AND+all:video+AND+all:tracking&max_results=10&sortBy=relevance
202. https://arxiv.org/abs/2312.01943
203. https://arxiv.org/abs/2602.03749
204. https://arxiv.org/abs/1503.06275
205. https://arxiv.org/abs/2201.07619
206. https://arxiv.org/abs/2402.09883
207. https://arxiv.org/abs/2504.11015
208. https://export.arxiv.org/api/query?search_query=all:ToonOut&max_results=5
209. https://huggingface.co/api/models?search=toonout&limit=12&sort=downloads
210. https://huggingface.co/api/models?search=birefnet%20anime&limit=12&sort=downloads
211. https://huggingface.co/api/models?search=sam%20anime&limit=12&sort=downloads
212. https://huggingface.co/api/models?search=anime%20parsing&limit=12&sort=downloads
213. https://huggingface.co/api/models?search=anime%20pose&limit=12&sort=downloads
214. https://huggingface.co/api/models?search=anime%20clip&limit=12&sort=downloads
215. https://huggingface.co/api/models?search=anime%20siglip&limit=12&sort=downloads
216. https://huggingface.co/api/models?search=danbooru%20clip&limit=12&sort=downloads
217. https://huggingface.co/api/models?search=anime%20body&limit=12&sort=downloads
218. https://huggingface.co/api/models?search=anime%20skin&limit=12&sort=downloads
219. https://huggingface.co/api/models?search=anime%20rating&limit=12&sort=downloads
220. https://huggingface.co/api/models?search=nsfw%20anime%20classifier&limit=12&sort=downloads
221. https://huggingface.co/api/models?search=illustration%20nsfw&limit=12&sort=downloads
222. https://huggingface.co/api/models?search=anime%20nsfw%20classifier&limit=12&sort=downloads
223. https://huggingface.co/api/models?search=safety%20checker%20anime&limit=12&sort=downloads
224. https://huggingface.co/api/models?search=anime%20clothes&limit=12&sort=downloads
225. https://huggingface.co/api/models/joelseytre/toonout/tree/main?recursive=true
226. https://huggingface.co/joelseytre/toonout/raw/main/README.md
227. https://huggingface.co/api/models/Zarxrax/BiRefNet-Real_Anime/tree/main?recursive=true
228. https://huggingface.co/Zarxrax/BiRefNet-Real_Anime/raw/main/README.md
229. https://huggingface.co/api/models/animetimm/vit_giantopt_patch16_siglip_384.dbv4-full/tree/main?recursive=true
230. https://huggingface.co/animetimm/vit_giantopt_patch16_siglip_384.dbv4-full/raw/main/README.md
231. https://huggingface.co/api/models/OysterQAQ/DanbooruCLIP/tree/main?recursive=true
232. https://huggingface.co/OysterQAQ/DanbooruCLIP/raw/main/README.md
233. https://huggingface.co/api/models/Stax124/anime-pose-detection-safetensors/tree/main?recursive=true
234. https://huggingface.co/Stax124/anime-pose-detection-safetensors/raw/main/README.md
235. https://huggingface.co/api/models/deepghs/timms/tree/main?recursive=true
236. https://huggingface.co/api/models?author=animetimm&limit=100
237. https://huggingface.co/api/models/animetimm/caformer_b36.dbv4-full/tree/main?recursive=true
238. https://huggingface.co/animetimm/caformer_b36.dbv4-full/raw/main/README.md
239. https://huggingface.co/api/models/animetimm/mobilenetv3_large_150d.dbv4-full/tree/main?recursive=true
240. https://huggingface.co/animetimm/mobilenetv3_large_150d.dbv4-full/raw/main/README.md
241. https://huggingface.co/api/models/animetimm/eva02_large_patch14_448.dbv4-full/tree/main?recursive=true
242. https://huggingface.co/animetimm/eva02_large_patch14_448.dbv4-full/raw/main/README.md
243. https://api.github.com/search/repositories?q=haram%20blur&sort=stars&per_page=8
244. https://api.github.com/search/repositories?q=halal%20filter&sort=stars&per_page=8
245. https://api.github.com/search/repositories?q=islamic%20content%20filter&sort=stars&per_page=8
246. https://api.github.com/search/repositories?q=modesty%20filter&sort=stars&per_page=8
247. https://api.github.com/search/repositories?q=purify%20nsfw&sort=stars&per_page=8
248. https://api.github.com/search/repositories?q=anime%20censor&sort=stars&per_page=8
249. https://api.github.com/search/repositories?q=auto%20censor%20anime&sort=stars&per_page=8
250. https://api.github.com/search/repositories?q=nsfw%20blur%20extension&sort=stars&per_page=8
251. https://api.github.com/search/repositories?q=hent-AI&sort=stars&per_page=8
252. https://api.github.com/search/repositories?q=nudenet&sort=stars&per_page=8
253. https://api.github.com/search/repositories?q=safe%20vision%20nsfw&sort=stars&per_page=8
254. https://api.github.com/search/repositories?q=%E5%8A%A8%E6%BC%AB%20%E6%A3%80%E6%B5%8B%20nsfw&sort=stars&per_page=8
255. https://api.github.com/search/repositories?q=anime%20nsfw%20detector&sort=stars&per_page=8
256. https://api.github.com/search/repositories?q=family%20friendly%20filter%20video&sort=stars&per_page=8
257. https://api.github.com/search/repositories?q=skin%20blur%20extension&sort=stars&per_page=8
258. https://github.com/alganzory/HaramBlur
259. https://github.com/hijam-git/Porda-AI
260. https://github.com/mohamedsadiqaguenaou/NoHaram
261. https://github.com/haithamassoli/NaqiHalalVideoFilter
262. https://github.com/darkmaster0345/HaramVeil
263. https://github.com/DarrnB/censor-studio
264. https://github.com/natethegreate/hent-AI
265. https://github.com/notAI-tech/NudeNet
266. https://www.ultralytics.com/license
267. https://github.com/ultralytics/ultralytics
268. https://github.com/roboflow/rf-detr
269. https://github.com/Megvii-BaseDetection/YOLOX
270. https://github.com/lyuwenyu/RT-DETR
271. https://github.com/Peterande/D-FINE
272. https://github.com/ShihuaHuang95/DEIM
273. https://github.com/facebookresearch/sam2
274. https://github.com/facebookresearch/sam3
275. https://github.com/IDEA-Research/GroundingDINO
276. https://github.com/ifzhang/ByteTrack
277. https://github.com/NirAharon/BoT-SORT
278. https://github.com/roboflow/supervision
279. https://github.com/infinitered/nsfwjs
280. https://github.com/GantMan/nsfw_model
281. https://github.com/vladmandic/human
282. https://github.com/SkyTNT/anime-segmentation
283. https://github.com/hysts/anime-face-detector
284. https://github.com/nagadomi/lbpcascade_animeface
285. https://github.com/zymk9/yolov5_anime
286. https://github.com/Bing-su/adetailer
287. https://github.com/ltdrdata/ComfyUI-Impact-Subpack
288. https://github.com/deepghs/imgutils
289. https://github.com/MatteoKartoon/BiRefNet
290. https://github.com/ZhengPeng7/BiRefNet
291. https://github.com/WongKinYiu/YOLO
292. https://github.com/MultimediaTechLab/YOLO
293. https://github.com/THU-MIG/yolov10
294. https://github.com/open-mmlab/mmdetection
295. https://github.com/jerryli27/AniSeg
296. https://github.com/Anzhc/aadetailer-reforge
297. https://huggingface.co/api/models?search=ToriiGate&limit=6&sort=downloads
298. https://huggingface.co/api/models?search=joycaption&limit=6&sort=downloads
299. https://huggingface.co/api/models?search=Florence-2%20PromptGen&limit=6&sort=downloads
300. https://huggingface.co/api/models?search=anime%20caption&limit=6&sort=downloads
301. https://huggingface.co/api/models?search=qwen3-vl%202b&limit=6&sort=downloads
302. https://huggingface.co/api/models?search=siglip2&limit=6&sort=downloads
303. https://huggingface.co/api/models?search=owlv2&limit=6&sort=downloads
304. https://huggingface.co/api/models?search=sam3&limit=6&sort=downloads
305. https://huggingface.co/api/models?search=sam2.1%20onnx&limit=6&sort=downloads
306. https://huggingface.co/api/models?search=shieldgemma&limit=6&sort=downloads
307. https://huggingface.co/api/models?search=llavaguard&limit=6&sort=downloads
308. https://huggingface.co/api/models?search=nsfw%20vlm&limit=6&sort=downloads
309. https://huggingface.co/Minthy/ToriiGate-0.5
310. https://huggingface.co/facebook/sam3
311. https://huggingface.co/facebook/sam3.1
312. https://huggingface.co/MiaoshouAI/Florence-2-base-PromptGen-v2.0
313. https://huggingface.co/google/shieldgemma-2-4b-it
314. https://huggingface.co/AIML-TUDA/LlavaGuard-v1.2-0.5B-OV-hf
315. https://huggingface.co/onnx-community/sam2.1-hiera-small-ONNX
316. https://huggingface.co/erax-ai/EraX-NSFW-V1.0/raw/main/README.md
317. https://huggingface.co/NSFW-API/NSFW_Segmentation/raw/main/README.md
318. https://yage.ai/anime-head-detection.html
319. https://civarchive.com/models/1313556
320. https://arxiv.org/abs/2512.01774v1
321. https://ai.meta.com/sam2
322. https://replicate.com/littletry/video-nsfw-filter/readme
323. https://norma.ncirl.ie/7961/1/rohitprasannakumar.pdf
324. https://huggingface.co/deepghs/anime_person_detection/raw/main/README.md
325. https://huggingface.co/api/models/Fuyucchi/yolov8_animeface/tree/main?recursive=true
326. https://huggingface.co/Fuyucchi/yolov8_animeface/raw/main/README.md
327. https://civitai.com/api/v1/models?username=Anzhc&limit=50
328. https://dghs-imgutils.deepghs.org/main/api_doc/detect/index.html
329. https://dghs-imgutils.deepghs.org/main/api_doc/validate/index.html
330. https://dghs-imgutils.deepghs.org/main/api_doc/tagging/index.html
331. https://dghs-imgutils.deepghs.org/main/api_doc/segment/index.html
332. https://raw.githubusercontent.com/SkyTNT/anime-segmentation/main/README.md
333. https://github.com/facebookresearch/sam3/blob/main/README.md
334. https://chromewebstore.google.com/detail/tahir/ihmoammkfbdpokfiiifajdkfglmfejca
335. https://github.com/grapeot/AnimeHeadDetector
336. https://huggingface.co/spaces/ljsabc/AnimeIns_CPU
337. https://huggingface.co/datasets/dreMaz/AnimeInstanceSegmentationDataset

---

## Ek (2026-11-13): deepghs.org taraması

deepghs.org yalnızca bir vitrin sitesi (Nuxt), model barındırmıyor; HF org'una (`huggingface.co/deepghs`, 74 herkese açık model) ve GitHub org'una yönlendiriyor. Raporda geçmeyen 56 model tarandı; ilgili olanlar:

| Model | Sınıflar | Lisans | Ne işe yarar |
|---|---|---|---|
| `deepghs/anime_teen` (`caformer_s36_v0`, `mobilenetv3_v0_dist`) | `contentious`, `safe_teen`, `non_teen` | MIT | Karakter genç/çocuk görünümlü mü? Gençlere yönelik sansürde "çocuk karakterin sakıncalı tasviri" için ek ağırlık. Doğruluk %75-78, tek başına karar vermemeli. Veri seti gated. |
| `deepghs/eattach_sankaku_rating` (`sankaku_rating_1l_s0`) | `safe`, `r15`, `r18` | kart yok | WD swinv2 v3 embedding'i üstüne 526K parametrelik kafa. Tagger zaten çalışıyorsa neredeyse bedava ikinci rating sinyali; `r15` ecchi/fan service eşiğine yakın. Doğruluk %70. |
| `deepghs/anime_portrait` | `person`, `halfbody`, `head` | OpenRAIL | Kare tam vücut mu, yarım vücut mu, sadece kafa mı. Sadece kafa olan karelerde vücut tespitini atlayıp hızlanmak için. |
| `deepghs/anime_classification` | `3d`, `bangumi`, `comic`, `illustration`, `not_painting` | MIT | `bangumi` = anime ekran görüntüsü; modellerin illüstrasyon için mi bölüm karesi için mi kalibre edileceğini seçmekte işe yarar. |
| `deepghs/videoutils` (GitHub, Apache-2.0) | — | Apache-2.0 | Anime video işleme kütüphanesi, WIP, son push 2024-12. Şimdilik kullanılabilir değil. |

Ayrıca `real_face_detection` / `real_head_detection` / `real_person_detection` gerçek fotoğraf modelleri (anime değil). Diğerleri (saç rengi, kulak, boynuz, estetik, AI-check vb.) bu projeyle ilgisiz.
