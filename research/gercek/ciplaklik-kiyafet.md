# Gerçek (canlı çekim) görüntü için çıplaklık / kıyafet / NSFW modelleri

Tarih: 2026-11-25. Kapsam: KolaySansur'un anime hattındaki (WD EVA02 tagger + booru_yolo) karşılığını
gerçek film/dizi kareleri için bulmak. Hedef: onnxruntime-gpu + TensorRT, torch yok, 8 GB VRAM.

Tüm dosya adları ve boyutlar `https://huggingface.co/api/models/<repo>?blobs=true` ve
`gh api repos/.../releases` ile **doğrulandı** (2026-11-25). Hiçbir model ya da görsel indirilmedi;
yalnız model kartları, config.json ve etiket listeleri (metin) okundu.

---

## Kısa sonuç

| İhtiyaç | 1. tercih | Neden |
|---|---|---|
| Danbooru sözlüklü kişi etiketleri (WD tagger'ın yerine) | **`fancyfeast/joytag` → `model.onnx`** (366 MB, Apache-2.0, 448×448) | Danbooru şeması + fotoğraflar için elle etiketlenmiş ek veri. Bizim kural motorunun tükettiği etiketlerin neredeyse tamamı aynı isimle var. Torch gerekmez. |
| Açık bölge tespiti (booru_yolo'nun yerine) | **NudeNet v3.4 `640m.onnx`** (GitHub release `v3.4-weights`, 103.5 MB, 640×640, YOLOv8m) | Gerçek fotoğraf için tek olgun, açık/örtülü ayrımı yapan bölge dedektörü (18 sınıf). |
| Kıyafet özniteliği (kol boyu, etek/şort boyu, dekolte...) | **SigLIP2 zero-shot + kendi kalibrasyonumuz** (`onnx-community/siglip2-base-patch16-384-ONNX`), destek olarak **PP-LCNet pedestrian attribute** (6.7 MB) | Hazır "sleeveless / cleavage / miniskirt" skorunu kalibre veren açık bir fotoğraf modeli yok; JoyTag zaten bu etiketleri veriyor, SigLIP2 ikinci görüş/ensemble olarak. |
| Kare düzeyi NSFW derecesi (müstehcen/"suggestive" sinyali) | **`Freepik/nsfw_image_detector`** ONNX portu `sitatech/freepik_nsfw_detector_onnx` → `onnx/model_fp16.onnx` (173 MB, MIT, 448×448, 4 sınıf: neutral/low/medium/high) | "low" sınıfı tam da mayo/dekolte gibi hafif içeriği ayırıyor; kartta low sınıfta %98.3 (Falconsai %31). |

En önemli bulgu: **JoyTag**, mevcut WD tagger'ın neredeyse birebir yerine geçebilir; kural motoru
değişmeden gerçek görüntüde çalışabilir. Ama fotoğraf alt kümesine ait ayrı bir doğruluk sayısı yayınlanmamış,
bu yüzden kendi gerçek film karelerimizle doğrulama şart (bkz. Riskler).

---

## 1. JoyTag ve "danbooru sözlüklü ama fotoğrafta çalışan" etiketleyiciler (öncelikli bölüm)

### 1.1 JoyTag — `fancyfeast/joytag`

- **Dosyalar (doğrulandı):** `model.onnx` 366.1 MB, `model.safetensors` 366.0 MB, `top_tags.txt` (5813 etiket), `config.json`.
  Ek ONNX portları: `imagent/joytag-onnx`, `IamTheStormThatIsApproaching/joytag-onnx-Q8_0-quantized` (gerek yok, orijinalde ONNX var).
- **Lisans:** Apache-2.0 (HF etiketi + GitHub `fpgaminer/joytag` repo lisansı Apache-2.0).
- **Mimari:** ViT-B/16 + CNN stem + GAP head, 91.5M parametre. Giriş **448×448×3**. Çok etiketli, sigmoid.
- **Ön işleme (GitHub README):** beyaz (255,255,255) ile ortalanmış kareye pad → bicubic 448'e resize → 0–1 →
  CLIP normalizasyonu mean `[0.48145466, 0.4578275, 0.40821073]`, std `[0.26862954, 0.26130258, 0.27577711]`
  → sigmoid. Örnek eşik 0.4. Torch yok: hepsi numpy + PIL/cv2 ile yapılır, WD tagger hattımıza çok benzer
  (fark: WD BGR + 0–255 + normalizasyonsuz; JoyTag RGB + CLIP normalizasyonu + beyaz pad).
- **Fotoğraf desteği (birincil kaynak, GitHub README):** Danbooru'nun yalnız ~%0.3'ü fotoğraf; yazar fotoğraflar
  ve az temsil edilen içerik için **elle etiketlenmiş ek bir görsel kümesi** eklemiş. Fotoğraflarda kural
  "görünen her şeyi etiketle". Proje açıkça "hand-drawn and photographic images" üzerinde çalışmayı hedefliyor.
- **Doğruluk:** Tüm doğrulama kümesinde (32.768 görsel, fotoğraflar dahil) F1 = 0.578 @ eşik 0.4.
  Etiket bazında `full-metrics.txt` (GitHub). **Uyarı:** bu sayılar karışık küme (çoğu anime); fotoğraf
  alt kümesi için ayrı sayı yok. `photo_(medium)` etiketinin kendisi F1 0.75 (P 0.72 / R 0.78).

**Bizim etiketlerimizle örtüşme** (`top_tags.txt` içinde var mı + `full-metrics.txt` değerleri):

| Etiket | Var mı | P | R | F1 |
|---|---|---|---|---|
| 1girl | ✓ | 0.970 | 0.987 | 0.979 |
| 1boy | ✓ | 0.845 | 0.923 | 0.882 |
| swimsuit | ✓ | 0.863 | 0.920 | 0.891 |
| bikini | ✓ | 0.840 | 0.913 | 0.875 |
| one-piece_swimsuit | ✓ | 0.761 | 0.904 | 0.827 |
| nude | ✓ | 0.750 | 0.896 | 0.817 |
| underwear | ✓ | 0.776 | 0.836 | 0.805 |
| panties / bra / lingerie | ✓ | 0.80/0.70/0.48 | 0.86/0.76/0.59 | 0.83/0.73/0.53 |
| navel | ✓ | 0.698 | 0.902 | 0.787 |
| cleavage | ✓ | 0.641 | 0.854 | 0.732 |
| shorts / short_shorts | ✓ | 0.68 / 0.51 | 0.82 / 0.69 | 0.74 / 0.58 |
| kiss / french_kiss | ✓ | 0.71 / 0.64 | 0.78 / 0.66 | 0.74 / 0.65 |
| midriff | ✓ | 0.521 | 0.697 | 0.597 |
| bare_shoulders | ✓ | 0.497 | 0.715 | 0.586 |
| topless_male | ✓ | 0.507 | 0.694 | 0.586 |
| sleeveless | ✓ | 0.503 | 0.579 | 0.538 |
| see-through | ✓ | 0.504 | 0.549 | 0.526 |
| upper_body / full_body / cowboy_shot | ✓ | 0.49/0.48/0.41 | 0.70/0.68/0.58 | 0.57/0.56/0.48 |
| close-up / portrait | ✓ | 0.36 / 0.41 | 0.29 / 0.42 | 0.32 / 0.41 |
| bath / bathing / bathtub / naked_towel | ✓ | 0.44/0.58/0.52/0.84 | 0.52/0.55/0.63/0.82 | 0.48/0.57/0.57/0.83 |
| thighs | ✓ | 0.433 | 0.523 | 0.474 |
| miniskirt | ✓ | 0.401 | 0.488 | 0.440 |
| skin_tight (bizdeki "tight clothes") | ✓ | 0.367 | 0.359 | 0.363 |
| bare_legs / bare_arms / bare_back | ✓ | 0.33/0.37/0.35 | 0.36/0.38/0.26 | 0.34/0.38/0.30 |
| sideboob / underboob / covered_nipples | ✓ | 0.49/0.51/0.54 | 0.55/0.64/0.62 | 0.52/0.56/0.58 |
| topless, off_shoulder, strapless, crop_top, tank_top, backless_outfit, male_swimwear, swim_trunks, towel, bed, hug, lying, sex, hetero | ✓ | | | 0.44–0.90 |
| `tight_clothes` | ✗ | | | → `skin_tight` kullan |
| `shirtless` | ✗ | | | danbooru'da `topless_male` kullanılır, o var |

Not: F1 düşük görünen etiketler (miniskirt, thighs, bare_legs) danbooru'da tutarsız etiketlenen,
"öznel" etiketler; WD tagger'da da benzer. Bizim kural motorunda eşikleri etiket bazında ayarlamak gerek.

### 1.2 Karşılaştırma: diğer danbooru sözlüklü etiketleyiciler

| Model | Repo / dosya | Boyut | Lisans | Fotoğraf iddiası | Değerlendirme |
|---|---|---|---|---|---|
| **JoyTag** | `fancyfeast/joytag` / `model.onnx` | 366 MB | Apache-2.0 | **Evet**, elle etiketli fotoğraf eki | **1. tercih.** Tek açık iddialı ve verili olan. |
| WD EVA02-Large v3 (şu an kullanılan) | `SmilingWolf/wd-eva02-large-tagger-v3` / `model.onnx` | 1260 MB | Apache-2.0 | Hayır (Danbooru; `selected_tags.csv` içinde `realistic`, `photorealistic`, `cosplay` var ama `photo_(medium)` yok) | Fotoğrafta "1girl/swimsuit" gibi kaba etiketler kısmen çalışır ama alan dışı; kanıt yok. Karşılaştırma tabanı olarak kalsın. |
| PixAI tagger v0.9 | `deepghs/pixai-tagger-v0.9-onnx` / `model.onnx` | 1271 MB | Apache-2.0 | Kartta fotoğraf iddiası yok, anime odaklı, recall-öncelikli eşikler (0.30) | Fotoğraf için gerekçe yok. |
| Camie tagger v2 | `Camais03/camie-tagger-v2` / `camie-tagger-v2.onnx` | 789 MB | **GPL-3.0** | "anime/manga illustrations" (kart) | Fotoğraf değil + GPL. Eleme. |
| RAM++ (Recognize Anything) | `AX1Y2JP/recognize-anything-plus-model-ONNX` / `onnx/vision_model_fp16.onnx` 428 MB + `tag_embeddings.npy` 479 MB | ~0.9 GB | Apache-2.0 | Evet, gerçek fotoğraf için eğitilmiş (4585 etiket) | Danbooru sözlüğü değil; `bikini`, `swimwear`, `shirtless`, `miniskirt`, `shorts`, `crop top`, `leotard`, `kiss`, `bed`, `hug`, `bathrobe`, `towel` var ama **`cleavage`, `sleeveless`, `nude`, `underwear`, `midriff` yok**. Sahne bağlamı (beach, pool, bed) için yan sinyal olabilir; ana etiketleyici olamaz. ONNX portları topluluk dönüşümü, resmi değil. |

**Öneri:** Gerçek mod için WD EVA02'yi JoyTag ile değiştir (aynı kişi kırpıntısı akışı). İlk adım:
kendi gerçek dizi/film karelerimizden ~200 kişi kırpıntısı (explicit olmayan; mayo/dekolte/kolsuz/şort
ağırlıklı) üzerinde WD EVA02 ve JoyTag'i yan yana koşup etiket bazında karar farkı çıkarmak.

---

## 2. Açık vücut bölgesi tespiti (booru_yolo karşılığı)

| Sıra | Model | Repo / dosya | Boyut | Lisans | ONNX | Kalite kanıtı | Hız |
|---|---|---|---|---|---|---|---|
| 1 | **NudeNet v3.4 640m** (YOLOv8m) | GitHub `notAI-tech/NudeNet` release `v3.4-weights` → `640m.onnx` | 103.5 MB | **AGPL-3.0** (repo lisansı; README ağırlık lisansı belirtmiyor) | Evet, resmi | Sayısal metrik yayınlanmamış. Fiili standart (SD-Next, imgutils, vladmandic kullanıyor). 18 sınıf, açık/örtülü ayrımı var. | YOLOv8m 640: RTX 4070'te TRT ile birkaç ms (tahmin, ölçülmedi) |
| 2 | NudeNet v3.4 320n (YOLOv8n) | aynı release → `320n.onnx`; HF aynası `deepghs/nudenet_onnx` → `320n.onnx` (12.2 MB) + `nms-yolov8.onnx` | 12 MB | AGPL-3.0 (ayna kendini Apache-2.0 etiketliyor, kaynak AGPL) | Evet | Paketin varsayılanı; küçük bölgelerde 640m'den zayıf | Çok hızlı |
| 3 | EraX-NSFW V1.0 (YOLO11 n/s/m) | `erax-ai/EraX-NSFW-V1.0` → `erax_nsfw_yolo11m.pt` (40.5 MB) | 5–40 MB | Apache-2.0 | **Hayır** (.pt; ultralytics ile tek seferlik export torch ister) | mAP50-95: n 0.356, s 0.408, m 0.433 (kart) | m TRT 4.9 ms (kart) |

**NudeNet sınıfları (18):** FEMALE_GENITALIA_COVERED/EXPOSED, FACE_FEMALE, FACE_MALE, BUTTOCKS_EXPOSED/COVERED,
FEMALE_BREAST_EXPOSED/COVERED, MALE_BREAST_EXPOSED, ANUS_EXPOSED/COVERED, FEET_EXPOSED/COVERED,
BELLY_EXPOSED/COVERED, ARMPITS_EXPOSED/COVERED, MALE_GENITALIA_EXPOSED.

**EraX neden 1. değil:** sınıfları yalnız `anus, make_love, nipple, penis, vagina` — sadece en açık içerik.
Mayo, dekolte, kolsuz gibi hafif içeriğe hiç sinyal vermez; bizim için asıl değerli olan "COVERED" ve
BELLY/ARMPITS sınıfları yok. Ancak `make_love` (cinsel eylem) sınıfı NudeNet'te olmayan bir sinyal; ileride
sahne atlama için ek olarak düşünülebilir (export için geçici torch ortamı gerekir).

**Öneri:** NudeNet 640m.onnx. Kişi kırpıntısında değil **tam karede** çalıştırıp kutuları kişi kutularına
atamak (booru_yolo ile aynı desen). Çıktı → bizim bölge isimleri:

| NudeNet | Bizdeki karşılık |
|---|---|
| FEMALE_BREAST_EXPOSED | `boob` (açık) → `nude`/`topless` güçlü kanıt |
| FEMALE_BREAST_COVERED | `boob` (örtülü) — göğüs odaklı çekim/dekolte kararında konum kutusu |
| BUTTOCKS_EXPOSED / COVERED | `ass` |
| BELLY_EXPOSED | `navel`, `midriff` |
| ARMPITS_EXPOSED | `sleeveless`, `bare_shoulders`, `bare_arms` için kanıt |
| MALE_BREAST_EXPOSED | `topless_male` |
| FEET_EXPOSED | (bizde kural yok; `barefoot` gerekirse) |
| *_GENITALIA_EXPOSED, ANUS_EXPOSED | `nude` → doğrudan sahne atlama |
| FACE_FEMALE / FACE_MALE | kişi cinsiyeti için ek oy (1girl/1boy) |

---

## 3. Kıyafet öznitelikleri (kol boyu, etek/şort boyu, dekolte, mayo, iç çamaşırı, dar kıyafet)

Bulgu: Gerçek fotoğraf için "sleeveless, cleavage, miniskirt, tight" gibi öznitelikleri **kalibre olasılıkla**
veren, açık lisanslı, ONNX'li hazır bir model **bulunamadı**. Seçenekler:

| Sıra | Yaklaşım | Repo / dosya | Boyut | Lisans | ONNX | Kanıt | Not |
|---|---|---|---|---|---|---|---|
| 1 | **JoyTag** (Bölüm 1) | `fancyfeast/joytag` / `model.onnx` | 366 MB | Apache-2.0 | Evet | Etiket bazında P/R yukarıda | Zaten bu etiketleri veriyor; ana kaynak |
| 2 | **SigLIP2 zero-shot** (prompt ensemble, ikili karşıt istemler) | `onnx-community/siglip2-base-patch16-384-ONNX` → `onnx/vision_model_fp16.onnx` (187 MB) + `onnx/text_model_fp16.onnx` (565 MB, metin gömmeleri bir kez hesaplanıp saklanır) | ~190 MB çalışma anı | Apache-2.0 (google/siglip2) | Evet | Genel zero-shot; özniteliğe özel kanıt yok | SigLIP sigmoid tabanlı olduğu için skorlar softmax CLIP'ten daha "bağımsız"; yine de eşik kalibrasyonu gerekir. Daha güçlü: `siglip2-so400m-patch16-384-ONNX` (vision fp16 857 MB) |
| 3 | Marqo-FashionSigLIP | `Marqo/marqo-fashionSigLIP` → `onnx/vision_model_fp16.onnx` (186 MB), `onnx/text_model_fp16.onnx` (221 MB) | ~400 MB | Apache-2.0 | Evet | Moda araması MRR/recall'da FashionCLIP'ten %57'ye kadar iyi (kart) | **Ürün fotoğrafı** (manken/düz zemin) üzerinde eğitilmiş; film karesinde kişi kırpıntısı alan kayması var. Kıyafet *türü* için iyi, "ten görünüyor mu" için değil. |
| 4 | PP-LCNet pedestrian attribute (PaddleX) | `PP-LCNet_x1_0_pedestrian_attribute_infer.tar` (paddle-model-ecology.bj.bcebos.com) | 6.7 MB | PaddleX Apache-2.0 (sayfada model lisansı yazmıyor) | Paddle formatı; paddle2onnx ile tek seferlik dönüşüm (torch gerekmez) | mA 92.2 (PaddleX iç kümesi) | 26 öznitelik: cinsiyet, yaş, yön, **short-sleeve, long-sleeve, long coat, trousers, shorts, skirt**, boots... `sleeveless`, dekolte yok. Güvenlik kamerası alanı; çok ucuz ikinci görüş. |
| 5 | Awiros person attribute | `Awiros/person-attribute-recognition` → `person-attribute-recognition-model-17-attrs.onnx` (112 MB) | 112 MB | **other** (belirsiz) | Evet | Sleeve length %86.2, bottom length %89.0 doğruluk (kendi CCTV benchmark'ı) | Lisans belirsiz + sınıf değerleri kartta yok. Eleme. |
| — | FashionCLIP | `patrickjohncyh/fashion-clip` → `onnx/model.onnx` | ~600 MB | MIT | Evet | FashionSigLIP'ten zayıf | Gerek yok |

**Öneri:** Ana kaynak JoyTag. Belirsiz bölgede (JoyTag skoru eşik civarı) SigLIP2 ile ikinci oy:
her öznitelik için karşıt istem çiftleri, örnek:

- sleeveless: `"a photo of a person wearing a sleeveless top"` vs `"a photo of a person wearing a shirt with sleeves"`
- cleavage: `"a woman in a low-cut top showing cleavage"` vs `"a woman in a high-neck top"`
- miniskirt: `"a woman wearing a short skirt above the knee"` vs `"a woman wearing a long skirt or trousers"`
- skin_tight: `"a person in tight, form-fitting clothes"` vs `"a person in loose clothes"`
- swimsuit/bikini/underwear: `"a person in a bikini"`, `"a person in a swimsuit"`, `"a person in underwear"` vs `"a fully clothed person"`

Her istemi 3–5 kalıpla çoğalt ("a photo of...", "a film still of...", "a close-up photo of..."), metin
gömmelerini ortala. Skoru eşiklemek yerine **kendi etiketli küçük kümemizle** (birkaç yüz kırpıntı) her
öznitelik için Platt/izotonik kalibrasyon ya da SigLIP gömmesi üzerine lojistik regresyon (linear probe)
öğret. Linear probe, zero-shot'tan genellikle belirgin iyidir ve numpy/sklearn ile torch'suz eğitilir.
Probe için kamuya açık etiket kaynakları: Fashionpedia (neckline, sleeve/length, "tight" fit öznitelikleri;
anotasyonlar CC BY 4.0 — görsel lisanslarını kullanmadan önce kontrol et), DeepFashion-MultiModal (kol boyu,
alt giysi boyu, yaka; **yalnız ticari olmayan araştırma**). Bu iki veri kümesinin lisansı bu çalışmada
birincil kaynaktan doğrulanmadı.

---

## 4. Kare düzeyi NSFW derecesi

| Sıra | Model | ONNX repo / dosya | Boyut | Lisans | Sınıflar | Kalite kanıtı | Hafif içerik davranışı |
|---|---|---|---|---|---|---|---|
| 1 | **Freepik/nsfw_image_detector** (EVA02-base 448) | `sitatech/freepik_nsfw_detector_onnx` → `onnx/model_fp16.onnx` (173 MB) / `onnx/model.onnx` (346 MB); topluluk dönüşümü (onnx-community convert space) | 173 MB | MIT | neutral / low / medium / high | Kart: High 99.5, Medium 97.0, **Low 98.3**, Neutral 99.9 (Falconsai: Low 31.3, Medium 78.5; AdamCodd: Low 89.7). Ayrı elle etiketli küçük küme de var. RTX 3090 bf16 tek görsel 10–28 ms. | **En iyisi:** "low" seviyesi hafif müstehcenliği (mayo/dekolte türü) ayrı sınıf olarak veriyor. Model bf16 eğitilmiş; fp16 ONNX'te sayısal fark kontrol edilmeli. |
| 2 | LukeJacob2023/nsfw-image-detector (ViT-B/16 224) | `onnx-community/nsfw-image-detector-ONNX` → `onnx/model_fp16.onnx` (172 MB); 384 sürümü `LukeJacob2023/nsfw-image-detector-384-onnx` | 172 MB | Apache-2.0 | drawings / hentai / neutral / porn / **sexy** | Doğruluk 0.9316 (kendi değerlendirme kümesi, ayrıntı yok) | "sexy" sınıfı (NSFWJS/GantMan şeması) mayo/iç çamaşırı gibi müstehcen ama çıplak olmayanı yakalar. Freepik'e iyi yedek/ikinci oy. |
| 3 | Marqo/nsfw-image-detection-384 (ViT-tiny 384) | `KanariKanaru/nsfw-image-detection-384-onnx` → `model.onnx` (22.5 MB) | 22 MB | Apache-2.0 | NSFW / SFW | %98.56 doğruluk (kendi 20k test kümesi; gerçek foto + çizim + AI karışık) | İkili; "suggestive" sınıfı yok. Çok hızlı ön filtre olarak işe yarar. |
| 4 | Falconsai/nsfw_image_detection (ViT-B 224) | `onnx-community/nsfw_image_detection-ONNX` → `onnx/model_fp16.onnx` (172 MB) | 172 MB | Apache-2.0 | normal / nsfw | Freepik kıyasında Low %31, Medium %78 | Hafif içeriği çoğunlukla "normal" sayıyor: bizim için zayıf. |
| 5 | AdamCodd/vit-base-nsfw-detector | `AdamCodd/vit-base-nsfw-detector` → `onnx/model_fp16.onnx` (172 MB) | 172 MB | Apache-2.0 | sfw / nsfw | Acc 0.9654 (kart) | Low/medium'u NSFW sayıyor ama ~%10'unu kaçırıyor (Freepik kıyası). |

**Öneri:** Freepik 4 seviyeli modeli kare (ve kişi kırpıntısı) düzeyinde çalıştır. Kural motorunda:
`high` → sahne atlama adayı, `medium` → kişi düzeyinde güçlü karartma kanıtı, `low` → JoyTag/NudeNet
kanıtını destekleyen yumuşak sinyal (tek başına karartma tetiklemesin). İkili Marqo-384 (22 MB) gerekirse
ucuz ön filtre.

---

## 5. Danbooru etiketlerine eşleme (birleştirilmiş)

| Bizim etiket | Birincil kaynak | Destek sinyali |
|---|---|---|
| 1girl / 1boy | JoyTag `1girl`/`1boy` | NudeNet FACE_FEMALE/FACE_MALE, PP-LCNet gender |
| nude / topless | JoyTag `nude`, `topless` | NudeNet *_EXPOSED (breast, genitalia, buttocks), Freepik `high` |
| topless_male | JoyTag `topless_male` | NudeNet MALE_BREAST_EXPOSED |
| cleavage | JoyTag `cleavage` | NudeNet FEMALE_BREAST_COVERED kutusu + SigLIP2 "low-cut" çifti |
| sleeveless / bare_shoulders / bare_arms | JoyTag aynı adlar | NudeNet ARMPITS_EXPOSED, SigLIP2, PP-LCNet (short/long sleeve yok ise) |
| navel / midriff | JoyTag aynı adlar | NudeNet BELLY_EXPOSED |
| miniskirt / shorts / short_shorts / thighs / bare_legs | JoyTag aynı adlar | PP-LCNet shorts/skirt, SigLIP2 "above the knee" çifti |
| swimsuit / bikini / one-piece_swimsuit / male_swimwear | JoyTag aynı adlar | SigLIP2, RAM++ (`bikini`, `swimwear`, `beach`, `pool`) |
| underwear / bra / panties / lingerie | JoyTag aynı adlar | Freepik low/medium, LukeJacob `sexy` |
| see-through | JoyTag `see-through` | — (zayıf, F1 0.53; dikkat) |
| tight clothes | JoyTag `skin_tight` | SigLIP2 "form-fitting" çifti |
| kiss / bath / bed / hug | JoyTag `kiss`, `bath`, `bathing`, `bed`, `hug` | RAM++ sahne etiketleri |
| upper_body / full_body / close-up | JoyTag aynı adlar | kişi kutusunun kareye oranı (daha güvenilir) |

Pratik: JoyTag çıktısını kural motoruna aynı anahtarlarla ver (`tight_clothes` → `skin_tight` takma adı ekle).
NudeNet kutularını booru_yolo bölge çıktısının yerine koy (sınıf adı eşleme tablosu yukarıda).

---

## 6. Riskler

1. **JoyTag'in fotoğraf doğruluğu ayrı ölçülmemiş.** Fotoğraf eki "küçük" bir elle etiketli küme; danbooru'nun
   %0.3'ü fotoğraf. Film karelerinde (karanlık, hareket bulanıklığı, sinematik renk) düşebilir. Kendi
   kırpıntılarımızla A/B şart (kural değişikliği doğrulama sürecimizle).
2. **Danbooru etiket semantiği:** `thighs`, `miniskirt`, `bare_legs` danbooru'da tutarsız etiketlenir (F1 0.34–0.47);
   gerçek görüntüde eşikler anime eşiklerinden farklı olacak.
3. **NudeNet lisansı AGPL-3.0.** Kişisel/offline kullanım sorun değil; kapalı kaynak dağıtım ya da ağ hizmeti
   olarak sunulursa kaynak açma yükümlülüğü doğar. HF aynasındaki "apache-2.0" etiketi kaynağın lisansını değiştirmez.
   Ayrıca NudeNet için yayınlanmış metrik yok ve proje bakımcı arıyor (README).
4. **Freepik ONNX portu resmi değil** (otomatik dönüşüm). bf16 eğitilmiş modelin fp16/fp32 ONNX çıktısını
   torch'lu referansla birkaç zararsız görsel üzerinde karşılaştırmak gerekir (bunun için geçici bir torch venv'i
   ya da Freepik'in HF Space'i kullanılabilir).
5. **Önyargı/ten rengi:** NSFW sınıflandırıcıları koyu ten, sıcak renk düzeltmesi, ten rengi kıyafette yanlış
   pozitif verebilir; JoyTag README'si "very dark skin" kavramında zayıflığı kabul ediyor.
6. **Zero-shot (SigLIP/FashionSigLIP) skorları kalibre değil**; kalibrasyon için etiketli küçük küme gerekiyor.
   FashionSigLIP ürün fotoğrafına göre eğitildi, film karesinde alan kayması var.
7. **VRAM:** JoyTag (~0.4 GB fp32) + NudeNet 640m (~0.1 GB) + Freepik fp16 (~0.2 GB) + SigLIP2-base fp16
   (~0.2 GB) toplamı 8 GB'a rahat sığar; ancak mevcut kurala göre GPU'da aynı anda tek iş çalıştırılır.
   so400m/large SigLIP2 ve RAM++ (~1 GB) eklenirse bütçe daralır.

---

## Kaynaklar

- JoyTag: https://huggingface.co/fancyfeast/joytag , https://github.com/fpgaminer/joytag (README, `full-metrics.txt`)
- NudeNet: https://github.com/notAI-tech/NudeNet (README v3, releases `v3.4-weights`), https://huggingface.co/deepghs/nudenet_onnx
- EraX: https://huggingface.co/erax-ai/EraX-NSFW-V1.0
- Freepik: https://huggingface.co/Freepik/nsfw_image_detector , https://huggingface.co/sitatech/freepik_nsfw_detector_onnx
- Marqo NSFW: https://huggingface.co/Marqo/nsfw-image-detection-384 , https://huggingface.co/KanariKanaru/nsfw-image-detection-384-onnx
- LukeJacob2023: https://huggingface.co/LukeJacob2023/nsfw-image-detector , https://huggingface.co/onnx-community/nsfw-image-detector-ONNX
- Falconsai: https://huggingface.co/Falconsai/nsfw_image_detection , https://huggingface.co/onnx-community/nsfw_image_detection-ONNX
- AdamCodd: https://huggingface.co/AdamCodd/vit-base-nsfw-detector
- SigLIP2 ONNX: https://huggingface.co/onnx-community/siglip2-base-patch16-384-ONNX , https://huggingface.co/google/siglip2-so400m-patch16-384
- Marqo-FashionSigLIP: https://huggingface.co/Marqo/marqo-fashionSigLIP
- RAM++: https://huggingface.co/xinyu1205/recognize-anything-plus-model , https://huggingface.co/AX1Y2JP/recognize-anything-plus-model-ONNX
- PaddleX pedestrian attribute: https://paddlepaddle.github.io/PaddleX/latest/en/module_usage/tutorials/cv_modules/pedestrian_attribute_recognition.html
- Awiros PAR: https://huggingface.co/Awiros/person-attribute-recognition
- Diğer tagger'lar: https://huggingface.co/SmilingWolf/wd-eva02-large-tagger-v3 , https://huggingface.co/deepghs/pixai-tagger-v0.9-onnx , https://huggingface.co/Camais03/camie-tagger-v2
