# Beden bölgesi bölütleme araştırması (avret bandı) — 2026-11-30

Soru (kullanıcı): "YOLO denedin mi? Ya da başka, daha iyi bir body part segmentation modeli var mı?" Hedef: göbek ile
diz kapağı altı arasını her durumda kapatabilen sağlam bir sinyal. Bu not yalnız birincil kaynaklara (resmî repo, makale,
model kartı) dayanıyor. Hiçbir model indirilmedi, GPU'da hiçbir şey koşulmadı. Hız rakamları tahmindir ve "tahmin"
diye işaretlendi.

## Bugünkü zincir neden kırılıyor

| Sorun | Kırılan halka | Neden |
|---|---|---|
| (1) Spartacus deri/kürk peştamal, altında çıplak uyluk | SegFormer-B2 ATR (`segformer_b2_clothes`) | ATR moda veri seti (17k vitrin/manken fotoğrafı). Kürk ve deri peştamal, loşluk ve bulanıklık eğitim dağılımında yok. Bant payı 0 ölçülüyor (GECE_PLANI 16:25: 251 ölçümün 11'i 0.03-0.08, eşik düşürmek işe yaramaz). |
| (2) Kadrajı dolduran bulanık bacak yakın planı | RTMO poz | Poz, kalça/diz noktası olmadan bant poligonunu kuramıyor. Başsız, gövdesiz bacak yakın planında güven 0. "Kadrajı dolduran başsız iz" kuralı 21:22'de RED (6/6 yanlış). |
| (3) Cool Hand Luke külotlu erkekler, "bacaklar baya gözüküyor" | Poligon geometrisi | Bant, anahtar noktalardan çizilen dörtgen (YARI_KALCA 0.45, YARI_DIZ 0.30). Uyluğun gerçek sınırını bilmiyor. Diz kapağı payı (DIZ_ALT 0.15) ve uyluk dış kenarı kaçıyor. |

Üç sorunun ortak kökü: bant **geometriden** (poz) çiziliyor, açıklık **ayrı bir giysi modelinden** ölçülüyor. İkisi de
bölgeyi piksel olarak bilmiyor. Beden bölgesi bölütleme modeli ikisini tek geçişte verir: "bu piksel uyluk derisi",
"bu piksel alt giysi". Poz gerekmez, kısmi bedende de çalışır.

## Karşılaştırma

| Model | Uyluk / bel sınıfları | Giysi ile çıplak deri ayrımı | ONNX | 8 GB VRAM, hız | Lisans | Kısmi beden, bulanıklık |
|---|---|---|---|---|---|---|
| **Sapiens2 seg** (Meta, Nis 2026, ICLR 2026) 0.4B / 0.8B / 1B / 5B | 29 sınıf: Left/Right_Upper_Leg, Left/Right_Lower_Leg, Torso, Lower_Clothing, Upper_Clothing, Apparel, Face_Neck, Hair, el/kol/ayak, ayakkabı/çorap, gözlük, dudak/diş/dil | Var, dolaylı: tek etiketli piksel sınıflaması ve ayrı giysi sınıfları olduğu için Upper_Leg = görünen uyluk derisi olmalı. Belgede açıkça yazmıyor, **ölçülerek doğrulanmalı**. Pelvis/kasık sınıfı yok (Torso + Lower_Clothing'e düşer). | Resmî yok. Topluluk: `WeReCooking/sapiens2-onnx` seg-0.4b fp16 777 MB (giriş 1×3×1024×768, PyTorch'a kosinüs 0.99999). `transformers` `AutoModelForSemanticSegmentation` destekliyor, kendi dışa aktarımımız da mümkün. | 0.4B: 1.26 TFLOP / 1024×768 kırpım. fp16 ağırlık ~0.8 GB. **Tahmin:** 4070 Laptop'ta ORT CUDA fp16 ile kırpım başına 60-150 ms, 2-3 GB VRAM. CPU'da saniyeler (pratik değil). | "Sapiens2 License": telifsiz, sınırlı. Gözetim, biyometrik işleme, kimlik tespiti, deepfake yasak. Ticari kullanımı ne açıkça veriyor ne yasaklıyor. Yerel, kişisel araç için uygun. Dağıtımda lisans metni eklenmeli. | Makale: 5K in-the-wild test setinde 0.4B 79.5 mIoU (Sapiens-1B v1: 53.8, SegFormer 45.2, Mask2Former 48.7, aynı eğitim verisiyle). Bölütleme denetimi 20K in-the-wild görüntüye çıkarılmış. Bulanıklık ve kısmi beden için **doğrudan kanıt yok**. |
| **Sapiens v1 seg** (Meta, ECCV 2024) 0.3B / 0.6B / 1B | 28 sınıf (Sapiens2'den yalnız gözlük eksik) | Aynı mantık | TorchScript / bf16 resmî. `onnx-community/sapiens-seg-0.3b` (yalnız q4f16 / uint8 nicemli) | Kendi dışa aktarım deneyenler: "ONNX çok yavaş", "1B dışındakilerin doğruluğu kötü (özellikle seg)", "768×1024 dışı girişler kötü" (ibaiGorordo/Sapiens-Pytorch-Inference) | **CC BY-NC 4.0** | Makale: tek kişili, çoğunlukla üçüncü şahıs görüntüyle ince ayar. "Karmaşık poz, kalabalık, ağır örtüşme zor." Sapiens2 her bakımdan önde → v1'e gerek yok. |
| **SCHP** (LIP 20 / ATR 18 / Pascal-Person-Part 7) | LIP/ATR: Left/Right-leg (çıplak bacak derisi), Pants, Skirt, Dress. Uyluk ile baldır **ayrı değil**. PPP: Upper Legs / Lower Legs / Torso (giysiden bağımsız beden parçası). | LIP/ATR: var (bugünkü SegFormer ile aynı sınıf mantığı, aynı zaaf). PPP: yok. | Resmî yok (.pth, ResNet-101) | Hafif (473×473). Tahmin: < 20 ms. | Kod MIT. Ağırlık ve veri seti lisansı belirtilmemiş. | LIP mIoU 59.4, PPP 71.5. 2019 modeli. ATR'yi zaten kullanıyoruz, sorun (1)'i çözmesi beklenmez. |
| **M2FP** (Mask2Former parsing; CIHP / LIP / PPP / MHP-v2) | CIHP: LIP'in 20 sınıfı (bacak bölünmemiş). PPP sürümü: Upper/Lower Legs. | CIHP: var. PPP: yok. | Resmî yok (Detectron2) | Orta-ağır | **CC BY-NC 4.0** (repo notu, ModelScope uyarısı) | Çok kişili. CIHP 69.15 mIoU. Uyluk ayrımı yok. |
| **CDGNet** (CVPR 2022) | LIP / CIHP / ATR sınıfları | Var (LIP/ATR) | Yok | Hafif | Araştırma kodu | ATR/LIP sınıf kümesi. Bugünkü modele göre sınıf kazancı yok. |
| **DensePose** (Detectron2, IUV / CSE) | 24 parça: Torso ön/arka, Upper Leg sağ/sol ön/arka, Lower Leg, kol, el, ayak, baş | **Yok, ama bilerek:** etiketçiler "giysinin arkasındaki beden parçasını tahmin et" diye yönlendirilmiş. Peştamal/etek altındaki uyluk **bölgesini** verir, açık mı kapalı mı söylemez. | Resmî yok (Detectron2, R-CNN tabanlı, dışa aktarımı zahmetli) | Orta (R50/R101-FPN) | Detectron2 kodu Apache-2.0. Model ağırlıklarının lisansı README'de ayrıca yazmıyor. | "Büyük örtüşmeyle başa çıkıyor" (makale niteliksel). Kişi kutusu (R-CNN) gerektirir; başsız bacak yakın planında kutu bulma riski var. |
| **BodyPix** (TF.js) | 24 parça (left/right upper leg front/back, torso front/back …) | Yok (beden bölgesi) | TF.js / tflite | Çok hafif, MobileNet / ResNet50 | Apache-2.0 | **Kullanımdan kaldırıldı** (yerine body-segmentation paketi). Düşük çözünürlük, kaba sınırlar. |
| **Ultralytics YOLO** (v8 / 11 / YOLO26 seg + pose) | Seg: yalnız COCO "person" (bizde RTMDet-Ins zaten bunu yapıyor). Pose: COCO-17 nokta (kalça, diz, bilek). **Beden parçası sınıfı yok.** | Yok | Kolay ONNX | Çok hızlı (YOLO26m-pose T4 TRT 5 ms) | **AGPL-3.0** (ya da ücretli kurumsal lisans) | Pose, RTMO ile aynı zaafa sahip: kalça/diz görünmezse bant yok. Sorunlarımızın hiçbirini çözmez. |
| **RTMPose / DWPose / RTMW** (COCO-WholeBody 133) | 17 beden + 6 ayak + 68 yüz + 42 el. Pelvis/uyluk için ek nokta yok. | Yok | Hazır ONNX (rtmlib) | Hızlı | Apache-2.0 | Bant geometrisine yeni bilgi katmaz. Yalnız ayak noktaları diz-altı yönünü iyileştirir. |
| **MediaPipe Pose** (segmentasyonlu) | 33 nokta + kişi maskesi (tek kişi) | Yok | tflite | Çok hızlı | Apache-2.0 | Tek kişi, kişi maskesi parça bilmez. |

Sonuç: Sorulan yönde gerçekten yeni bilgi veren tek aday **Sapiens2 seg**. Bacağı üst/alt diye ayırıyor, giysiyi deriden
ayırıyor, poza ihtiyaç duymuyor ve aynı eğitim verisinde SegFormer'ı 45 → 79.5 mIoU geçiyor. YOLO bir beden parçası
modeli değil: kişi maskesi ve COCO-17 nokta veriyor, bunlar bizde zaten var. DensePose tamamlayıcı olarak ilginç (giysi
altındaki uyluk bölgesi) ama dışa aktarımı ağır, öncelik değil.

## Öneri: Sapiens2-0.4B ile pikselden bant

Bant geometriden değil, sınıf haritasından kurulur. Her iz kırpımında (bugünkü Giysi kırpımının yerine,
GIYSI_ADIM'da bir):

1. **Açıklık:** `U = Left_Upper_Leg ∪ Right_Upper_Leg` (görünen uyluk derisi). Kararı bant payıyla değil mutlak alanla
   ver: U alanı / kişi alanı ≥ e₁ **ya da** U alanı ≥ e₂ px. Böylece peştamal bandın çoğunu kaplasa da altında görünen
   uyluk yeter.
2. **Karartılacak bölge (açıksa):** `U ∪ Lower_Clothing ∪ diz payı ∪ bel payı`.
   - *Diz payı:* `Lower_Leg` piksellerinden U sınırına en çok k·(uyluk genişliği) uzaklıktakiler. Diz kapağı altı böylece
     poz olmadan kapanır (CHL sorunu).
   - *Bel payı (göbek):* Torso'nun Lower_Clothing/U sınırına yakın alt şeridi. Yükseklik: poz varsa bugünkü GOBEK kuralı,
     yoksa Torso'nun dikey boyunun ~%30'u ya da uyluk genişliğinin katı.
   - Lower_Clothing her zaman dahil: külot/peştamal zaten kapalı, ama bant boşluksuz görünür ve sınırdaki kenar
     piksellerini kapatır.
3. **Poz yedek olur:** Poz varsa göbek yüksekliği için kullanılır. Yoksa (yakın plan) yalnız sınıf haritasıyla bant çizilir.
   Bu, sorun (2)'yi ilkesel olarak çözer.
4. **Kol düzeltmesi düşer:** Sapiens'te el ve önkol ayrı sınıf. Bugünkü kol_maskesi çıkarması gereksizleşir.

### Riskler

- **Deri/giysi ayrımı varsayımı doğrulanmadı.** Meta belgeleri Upper_Leg'in yalnız deri mi olduğunu açıkça yazmıyor.
  Ten rengi taytta, ten rengi şortta ya da deri pantolonda uyluk diyebilir. İlk ölçümde test edilmeli.
- **Bulanıklık ve kısmi beden için kanıt yok.** Sapiens v1 tek kişili, tam bedenli görüntüyle eğitilmiş. Sapiens2 in-the-wild
  denetimi 20K görüntüye çıkarmış, ama kadrajı dolduran odak dışı bacak bu dağılımda mı, bilinmiyor.
- **Peştamal kürkü:** Kürk "Hair" ya da "Apparel" çıkabilir. Bunun bant kararına zararı yok (açıklık U'dan ölçülüyor),
  ama karartma bölgesine Apparel da katılmalı mı, ölçümle karar verilmeli.
- **Pelvis sınıfı yok:** Göbek sınırı yine sezgisel. Erkek çıplak gövde açık kalmalı (SINIR), bu yüzden Torso'nun tamamı
  asla karartılmamalı.
- **Fazla karartma:** Şort/etekli herkes (sokak, plaj, spor) kararır. Kullanıcı kuralına göre bu doğru ("ister erkek ister
  kadın"), ama OTS çekimlerde ön plandaki bulanık **giyinik** bacağın U sayılması tehlikesi var. Bugünkü RED'deki 6 örnek
  (kotlu bacak, kürk pelerin, goril maskesi) kesinlikle U = 0 vermeli.
- **Maliyet:** 1024×768'de ViT. CPU'da pratik değil, GPU sırası gerekir. Topluluk ONNX'inin doğruluğu (fp16, kosinüs
  0.99999) iddia; kendi `transformers` dışa aktarımımızla karşılaştırılmalı. Dış veri (`.onnx.data`) dosyası grafikle aynı
  dizinde olmalı.
- **Lisans:** v1 NC. Sapiens2 kullanım kısıtlı (gözetim/biyometri yasak). Video karartma bu kısıtlara girmiyor, ama
  dağıtılırsa LICENSE eklenmeli.

## Üç adımlı deneme planı

Her adım render etmeden, avret.json'daki iz/kare listesi üzerinden kırpım ölçümüdür. GPU boşken koşulur.

1. **Sınıf doğrulama (tek kareler, gözle + sayı).** Sapiens2-0.4B fp16 ONNX ile şu karelerin iz kırpımları:
   - Spartacus klip_186: 127 sn iz 223 (bulanık ön plan uyluk, bugün poz 0, giysi 0), 130 sn iz 241 (maske kenarı),
     114-150 sn çıplak uyluklu gladyatörler (bugün 0.09-0.97) ve iz 243 (diz boyu pantolon, beklenen U ≈ 0).
   - Cool Hand Luke koğuş 156-192 sn külotlu erkekler.
   - Negatifler: The Boys 318-345 sn (pantolon/kot, 41 ölçüm), 21:22 RED'deki 6 kare (#9 kot + motosiklet, #13 kürk pelerin,
     #20 goril maskesi, #27 eller).
   - Ölçü: kırpım başına sınıf haritası görseli + U px / kişi px. Geçme ölçütü: pozitiflerde U > 0 ve sınır uyluğu kapsıyor;
     negatiflerin hepsinde U ≈ 0 (< %1). Aynı karelere SegFormer ATR bacak payı yan yana yazılır.
2. **Bant kapsamı (Spartacus + CHL, ~40 kare).** Önerilen bölgeyi (U ∪ Lower_Clothing ∪ diz/bel payı) bugünkü poligonla
   karşılaştır. Her karede elle "açık uyluk/diz görünüyor mu" işaretle (deneme/ altında 1 fps kare ızgarası).
   Ölçü: kaçan açık uyluk karesi sayısı (bugün vs Sapiens), göğüse/baldıra taşma piksel payı. Ayrıca kırpım başına ms ve
   VRAM tepe değeri (nvidia-smi). Kabul: Spartacus 15.0-15.5 / 18.0-18.5 sn karar videosu anları ve CHL bacakları kapanıyor.
3. **Set A/B (fazla karartma).** Avret ölçümünü Sapiens'e çeviren deneme bayrağıyla (ör. `KS_AVRET_SAPIENS`) 30 set
   klibi + erkek iç çamaşırı videoları (Spartacus, CHL) yeniden render. Ölçü: avret karartılan iz-saniye (önce/sonra),
   yeni karartılanların örnek karelerine göz (giyinik bacak = fazla), toplam render süresi artışı. Kabul: yeni fazla
   karartma yalnız gerçekten açık uyluklu (şort/etek/mayo) kişilerde. Geçerse "bu sahneyi atla" yerine karartma moduna
   dönülür.

0.4B 1. adımda yetersiz kalırsa sıradaki aday 0.8B (fp32 3.3 GB, 8 GB'a sığar ama yavaş). DensePose ancak "giysi
altındaki uyluk bölgesi" ayrıca gerekirse (ör. uzun etek altı) denenir.

## Kaynaklar

- Sapiens v1 repo ve lisans (CC BY-NC 4.0): https://github.com/facebookresearch/sapiens · https://raw.githubusercontent.com/facebookresearch/sapiens/main/LICENSE
- Sapiens v1 seg sınıfları/kontrol noktaları: https://raw.githubusercontent.com/facebookresearch/sapiens/main/lite/docs/SEG_README.md
- Sapiens v1 makalesi: https://arxiv.org/abs/2408.12569 · https://arxiv.org/html/2408.12569v1
- Sapiens2 repo, seg belgesi, lisans: https://github.com/facebookresearch/sapiens2 · https://raw.githubusercontent.com/facebookresearch/sapiens2/main/docs/SEG.md · https://raw.githubusercontent.com/facebookresearch/sapiens2/main/LICENSE.md
- Sapiens2 makalesi (Tablo 4 mIoU): https://arxiv.org/abs/2604.21681 · https://arxiv.org/html/2604.21681
- Sapiens2 transformers belgesi: https://huggingface.co/docs/transformers/model_doc/sapiens2
- Sapiens2 topluluk ONNX: https://huggingface.co/WeReCooking/sapiens2-onnx
- Sapiens v1 ONNX deneyimi: https://github.com/ibaiGorordo/Sapiens-Pytorch-Inference · https://huggingface.co/onnx-community/sapiens-seg-0.3b
- SCHP: https://github.com/GoGoDuck912/Self-Correction-Human-Parsing
- M2FP: https://github.com/soeaver/M2FP
- DensePose: https://raw.githubusercontent.com/facebookresearch/detectron2/main/projects/DensePose/README.md · https://ar5iv.labs.arxiv.org/html/1802.00434
- BodyPix: https://github.com/tensorflow/tfjs-models/tree/master/body-pix
- Ultralytics pose: https://docs.ultralytics.com/tasks/pose/

## Deneme adım 1 sonucu (1 Ara 2026, 00:45)

- Model: topluluk ONNX `seg_0.4b_fp16` (models/gercek/sapiens2, giriş 1×3×1024×768, RGB, ImageNet ortalama/sapma ×255).
- **Sınıf sırası v1'den farklı, alfabetik** (resmî docs/SEG.md): 0 Background, 1 Apparel, 2 Eyeglass, 3 Face_Neck, 4 Hair,
  5 Left_Foot, 6 Left_Hand, 7 Left_Lower_Arm, 8 Left_Lower_Leg, 9 Left_Shoe, 10 Left_Sock, 11 Left_Upper_Arm,
  12 Left_Upper_Leg, 13 Lower_Clothing, 14 Right_Foot, 15 Right_Hand, 16 Right_Lower_Arm, 17 Right_Lower_Leg, 18 Right_Shoe,
  19 Right_Sock, 20 Right_Upper_Arm, 21 Right_Upper_Leg, 22 Torso, 23 Upper_Clothing, 24-28 dudak/diş/dil.
  v1 sırasıyla okununca anlamsız çıkıyor (ilk denemede "Lower_Lip" yüz binlerce piksel).
- Spartacus klip_186 127 sn uzaktaki gladyatör: Torso / Lower_Clothing (deri peştamal) / Upper_Leg (çıplak uyluk) DOĞRU
  ayrılıyor — bugünkü SegFormer bu kişide bant payını 0 ölçüyordu. CHL koğuş yataktaki adam: Torso + Lower_Clothing doğru.
- Zayıf: kadrajı dolduran bulanık ön plan figürü (127 sn iz 223) çoğunlukla Lower_Leg/Shoe etiketleniyor → en zor vaka
  çözülmedi; ayrıca ızgara (checkerboard) gürültüsü bulanık/karanlık kırpımda belirgin.
- Hız: ORT CUDA (kolaysansur.gpu sağlayıcıları) 0.55 sn/kırpım (ilk çağrı 1.4 sn); 768×576 giriş kabul etmiyor (sabit
  boyut). Tam film için pahalı → yalnız bant gereken çekimlerde seyrek örnek (≤2/sn/kişi) + mevcut maske takibiyle yayma;
  TensorRT EP denenmedi (hızlandırma adayı).
- Sonraki adım: 2. adım (bant kapsamı ölçümü ~40 kare, SegFormer poligonuyla karşılaştırma).

## Deneme adım 2 sonucu (1 Ara 2026, 01:40)

Spartacus karar videosu (klip_186 112-152 sn, avret_sparta2.mp4, kaynakla birebir hizalı, fark 1.7-12): saniyede bir kare,
RTMDet kişi kırpımı → Sapiens2 Upper_Leg (12, 21) pikselleri ∧ kişi maskesi; bugünkü render'ın bu piksellerden karartılmış payı.
- 38 kişi-kare (uyluk ≥800 px): ortalama kapalı **%55.7**, 20'si %80'in altında (11'i %0).
- Görsel denetim: kaçanların çoğu GERÇEK (peştamal kenarından/altından görünen uyluk, orta-uzak plan gladyatörler).
- 18.5 sn kadrajı dolduran bulanık bacaklar (kullanıcının şikâyeti): Sapiens2 de çoğunu Upper_Leg saymıyor (%44 kapalı
  ölçüldü ama büyük kısım Lower_Leg/Background) → bu vaka için ayrı çözüm gerekir (başsız büyük iz kuralı / atlama).
- Sonuç: Sapiens2 bant için ölçülebilir kazanç (orta plan), en zor vakayı çözmüyor. Adım 3 (KS_AVRET_SAPIENS ile render
  entegrasyonu + set A/B, fazla karartma denetimi; hız 0.55 sn/kırpım → seyrek örnek + iz maskesiyle yayma) SIRADA.
