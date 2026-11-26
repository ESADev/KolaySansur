# Gerçek (live-action) film/dizi: sahne tespiti modelleri, önceki işler, çekim sınırı, doğrulama verisi

Tarih: 2026-11-25. Kaynaklar birincil (HF API dosya listeleri, GitHub, arXiv). Hiçbir model veya
müstehcen içerik indirilmedi; boyutlar HF API'sinden okundu. Lisansı belirtilmeyenler "belirtilmemiş" yazıldı.

## Tek cümlelik özet

Anime'de WD tagger'ın yaptığı işi gerçek görüntüde **SigLIP2 görüntü gömmesi + az örnekli (few-shot)
doğrusal sonda** yapsın. Öpüşme gibi hareketle anlaşılan şeylere **X-CLIP / VideoMAE-K400** ikinci görüş
versin. Çıplaklığı **NudeNet 640m** bulsun, mekan bağlamını (banyo/yatak odası/havuz) **Places365** versin. Çekim sınırı
için **TransNetV2 ONNX** (31 MB) kullanılsın: ucuz, geçişleri (dissolve/fade) de buluyor. Bu sahada
otomatik çalışan, açık kaynak ve doğruluğu kanıtlanmış bir sistem yok. Ticari örnekler (VidAngel,
ClearPlay) insan etiketiyle çalışıyor.

---

## 1. Sahne sınıflandırma modelleri

### 1.1 Sıralı kısa liste

| # | Model (repo id / dosya) | Ne verir | Boyut (kullanılacak dosya) | Lisans | ONNX | Not |
|---|---|---|---|---|---|---|
| 1 | `onnx-community/siglip2-so400m-patch14-384-ONNX` → `onnx/vision_model_fp16.onnx` (+ metin için `onnx/model*.onnx` veya text kulesi) | Kare başına gömme (1152-d). Metin istemiyle **sigmoid** skor, istem başına bağımsız olasılık | vision fp16 857 MB, int8 434 MB | Google SigLIP2 Apache-2.0 (repo kartında lisans alanı boş) | Var (transformers.js export) | En güçlü sıfır-atış. Sigmoid olduğu için her etiket ayrı eşiklenebiliyor, CLIP'in softmax'ı gibi karşıt istem gerektirmiyor |
| 2 | `onnx-community/siglip2-base-patch16-256-ONNX` → `onnx/vision_model_fp16.onnx` | Aynısı, 768-d | 186 MB (int8 95 MB) | Apache-2.0 (üst model) | Var | Hızlı ön eleme / düşük VRAM yolu. Aynı ailede 224/384/512 ve `large-patch16-256` (vision fp16 632 MB) da var |
| 3 | `imbcmdth/xclip-onnx` → `video_tower.onnx`, `text_tower.onnx` (kaynak: `microsoft/xclip-base-patch16-kinetics-600`) | **8 karelik klip** gömmesi (512-d) + metin. Hareket içeren eylemlerde sıfır-atış | 500 MB + 254 MB fp32 | MIT | Var (topluluk exportu, opset 17, sabit şekil `[1,8,3,224,224]`) | Öpüşme ile yakın konuşmayı ayırmada kareden iyi olma ihtimali var. İndirme sayısı 0, doğrulanmamış export |
| 4 | `qualcomm/Video-MAE` → `Video-MAE.onnx` (Kinetics-400 checkpoint, 224) | 400 sınıf softmax. İlgili sınıflar: **`kissing` (176)**, `hugging`, `taking a shower` (347), `massaging back/legs`, `tickling`, `slow/salsa/tango dancing`, `swimming *` | ~(base ≈ 87M param) | CC-BY-4.0 (Qualcomm), üst model VideoMAE (CC-BY-NC-4.0, kontrol et) | Var | Hazır **kissing** sınıfı var ama YouTube kliplerinden öğrenilmiş, film çekim diliyle alan farkı büyük. Softmax olduğu için 400 sınıf arasında skor dağılıyor; doğrudan eşik yerine logit veya özellik + sonda kullan |
| 5 | NudeNet v3.4 → `640m.onnx` (GitHub release `notAI-tech/NudeNet` v3.4-weights) | Kutu: açık göğüs/kalça/cinsel organ, kapalı bölgeler, yüz | 103.5 MB (320n: 12.2 MB) | **AGPL-3.0** | Var | Gerçek görüntüde çıplaklık için fiilen standart (PureFrame de bunu kullanıyor). Öpüşme/yatak sahnesi vermez |
| 6 | `mlboydaisuke/Places365-ResNet18-OpenVINO` → `places_fp16.onnx` | 365 mekan sınıfı: `bathroom`(45), `shower`(303), `bedroom`(52), `bedchamber`(51), `hotel_room`(182), `jacuzzi/indoor`(195), `sauna`(295), `locker_room`(219), `dressing_room`(126), `swimming_pool/indoor|outdoor`(325/326), `swimming_hole`(324), `beach`(48) | 45.5 MB | MIT (CSAIL Places365) | Var | Bağlam sinyali olarak ucuz. "Banyo" tek başına atlama sebebi değil, NudeNet veya SigLIP ile birleşmeli |
| 7 | `AdamCodd/vit-base-nsfw-detector` → `onnx/model_fp16.onnx` | İkili sfw/nsfw | 172 MB | Apache-2.0 | Var | Kaba "kare uygunsuz mu" sinyali. Alternatifler (ONNX yok, safetensors): `Falconsai/nsfw_image_detection` (Apache-2.0), `Marqo/nsfw-image-detection-384` (22 MB, Apache-2.0), `Freepik/nsfw_image_detector` (MIT). Bunlar porno/explicit odaklı, öpüşme ve romantik yakınlığı genelde kaçırır |
| 8 | `Xenova/clap-htsat-unfused` → `onnx/audio_model_fp16.onnx` | Ses gömmesi + metin ("kissing sounds", "moaning", "shower running") | 60 MB (+ text 251 MB fp16, metin gömmeleri bir kez hesaplanıp saklanabilir) | LAION CLAP (kartta boş; üst model Apache-2.0) | Var | Ziai'nin öpüşme çalışmasında ses kolu tek başına bile anlamlı katkı veriyor (aşağıda) |
| 9 | `Xenova/clip-vit-large-patch14` → `onnx/vision_model_fp16.onnx` | OpenAI CLIP ViT-L/14 gömme | 609 MB | MIT (OpenAI) | Var | SigLIP2'ye göre zayıf. Tek artısı: LAION'un `CLIP-based-NSFW-Detector` MLP'si bu gömme üzerinde çalışıyor (Keras, ONNX'e çevirmek gerekir) |

Bulunamayanlar: hazır, ONNX'li, film sahnesi için eğitilmiş bir "öpüşme/romantik yakınlık/yatak sahnesi"
sınıflandırıcısı **yok**. MovieNet'in sahne etiketleri ve SenBen'in öğrenci modelleri araştırma
lisanslı (aşağıda).

### 1.2 Hangi sahneyi hangi sinyal yakalar (öneri)

| Anime'deki atlama sebebi | Gerçek görüntüde birincil sinyal | Destek sinyali |
|---|---|---|
| Öpüşme | SigLIP2 sondası ("two people kissing on the lips") | X-CLIP veya VideoMAE `kissing`, CLAP ses |
| Romantik yakınlık / öpmek üzere | SigLIP2 sondası (yüzler çok yakın, sarılma) | VideoMAE `hugging`, çekim süresi |
| Elleme / üstüne yatma | SigLIP2 sondası | NudeNet kutuları, kişi kutularının örtüşmesi |
| Banyo / duş / onsen | Places365 `shower/bathroom/jacuzzi/sauna` + NudeNet | VideoMAE `taking a shower`, SigLIP2 |
| Yatak / sevişme sahnesi | SigLIP2 sondası (`bedroom` + çıplak omuz + yatay beden) | Places365 `bedroom/hotel_room`, NudeNet, CLAP |
| Çıplaklık | NudeNet 640m | nsfw ikili sınıflandırıcı |
| Plaj / havuz / mayo | Places365 `beach/swimming_pool` + NudeNet (açık kalça/göğüs) | SigLIP2 |
| Bedene odaklanan kamera (upskirt vb.) | SigLIP2 sondası ("close-up of buttocks/legs") | NudeNet kapalı kalça kutusunun kareyi doldurması |

### 1.3 Neden düz sıfır-atış eşiği yerine az örnekli sonda

- SigLIP/CLIP sıfır-atış skorları istem cümlesine çok duyarlı. "kissing" istemi yüz yüze konuşmada,
  dans sahnesinde ve sarılmada da yükselir. Kare başına sigmoid skorun kalibrasyonu da etiketten
  etikete değişir.
- Pratik yol: SigLIP2 görüntü gömmesini **çekim başına 3-5 kare** için bir kez hesapla ve önbelleğe al (mevcut
  içerik adresli önbellek düzeniyle uyumlu). Elle etiketlenmiş birkaç yüz kare (kendi test
  dizilerinden, explicit olmayan öpüşme/yakınlık/banyo kareleri) ile etiket başına lojistik regresyon
  eğit. Sıfır-atış metin gömmesini sondanın başlangıç ağırlığı veya ek özellik olarak kullan.
  Sonda numpy/sklearn ile çalışır, torch gerekmez.
- Çekim içinde zaman toplaması: max yerine "k karenin en az m'si eşik üstü" kuralı ve komşu çekimlerle
  histerezis. Anime'deki yayma ve görünürlük kurallarının mantığı burada da geçerli.

### 1.4 İlgili makale ve veri setleri

| Kaynak | Ne | Erişim | Kullanım değeri |
|---|---|---|---|
| Ziai, *Detecting Kissing Scenes in a Database of Hollywood Films*, arXiv:1906.01843, kod `github.com/amirziai/kissing-detector` | 1 saniyelik parçalar, ResNet-18 (son kare) + VGGish (son 960 ms), birleştirilip doğrusal katman. Sonra parçaları sahneye birleştiren segmentör. Doğrulama F1: tam model 0.95, VGGish'siz 0.91, ResNet'siz (yalnız ses) 0.87, donmuş 2D ResNet tabanı yaklaşık 0.6. 3D ResNet-34 (Kinetics ön-eğitimli) 0.88, yani yardım etmemiş | Veri yayımlanmamış (CMU Fatahalian lab'ın 600 filmlik arşivinden 100 film elle etiketlenmiş) | Mimari ders: **kare + ses yeterli, 3D video modeli şart değil**. Önceden eğitilmiş özellik donukken zayıf, ince ayar şart. Küçük veri (100 film), IEEE Spectrum 80 videodan sonra "marjinal iyileşme" diyor |
| SenBen (Akyon & Temizel, arXiv:2604.08819, CVPRW 2026), `fcakyon/senben` | 157 filmden (1982-2023) 13 999 kare, sahne grafiği, 16 MECD güvenlik etiketi, `kissing` yüklemi, `naked` niteliği. Öğrenci modelleri `fcakyon/senben-q2l-agg`, `fcakyon/senben-q2l-bal` (Florence-2, 241M) | **Kapılı, araştırma/eğitim amaçlı, ticari değil, yeniden dağıtım yok** | Gerçek filmden etiketli kare bulmak için en yakın kaynak. Kişisel, ticari olmayan doğrulama için başvurulabilir. Model lisansı ayrıca kontrol edilmeli (HF API anonim erişimi reddetti) |
| MECD (Kaggle) | SenBen'in kaynağı. Film kareleri + 16 güvenlik etiketi | Kaggle | Etiket listesi doğrulanamadı |
| LSPD (2022) | Görüntü + video. porn/normal/sexy/hentai/drawing, vücut bölgesi segmentasyonu | İstekle | Porno odaklı, öpüşme ve romantik yakınlık yok |
| NPDI800 (2013), NPDI/Pornography-2k (2016) | Video, ikili porno/değil | İstekle | Aynı sorun: film içi hafif sahneleri kapsamıyor |
| MovieNet (2021), LVU (2021), Movies2Scenes (2022) | Film sahnesi temsil öğrenme. Movies2Scenes sex/violence/drug sınıflandırıyor | Kısmen açık | Fikir kaynağı. Hazır kullanılabilir model yok |
| MM-Trailer (2021), Akyon *Deep Architectures for Content Moderation and Movie Content Rating* (arXiv:2212.04533) | Fragman düzeyinde yaş derecesi | Arşiv | Sahne zamanı vermiyor |
| 110K Sensitive Video Dataset (IEEE DataPort) | 51k porno, 2k gore video, önceden çıkarılmış özellik | DataPort | Kapsam dışı |

Liste için iyi bir başlangıç noktası `github.com/fcakyon/content-moderation-deep-learning`.

---

## 2. Önceki işler (aile filtresi / sansür)

| Proje | Tür | Yöntem | Ders |
|---|---|---|---|
| **PureFrame** (`github.com/MayonaiseLover/PureFrame`, PyPI `pureframe`, MIT) | Açık kaynak, yerel, Python | PySceneDetect ile çekim → örneklenmiş karelerde NudeNet + CLIP sahne sınıflaması (cinsel eylem) → yalnız sonucu değiştirebilecek çekimlerde PANNs ses ("moaning") → kategori başına eşikle skor birleştirme → **düzenlenebilir JSON sansür planı** → takipli bulanıklaştırma + FFmpeg | Bize en yakın mimari. Kendi uyarıları: mayo/çıplak sporcu için "sahne bağlamı" katsayısı gerekmiş, müze ve ameliyat için ayrı profil, karanlık/küçük/uzak konu için karo yakınlaştırmalı tekrar tarama. "Bazı explicit içerik kaçabilir." diyor. Performans ölçümü sentetik 30 sn klipte, gerçek film doğruluğu raporlanmamış. Son sürümde provenance metadata yok |
| **VideoSkip** (`github.com/fruiz500/VideoSkip-extension`, GPL-3.0) + videoskip.org/exchange | Tarayıcı eklentisi | **Elle yazılmış** skip dosyaları (zaman aralığı + kategori + seviye), topluluk değişimi | İnsan etiketi, farklı kaynaktan videoya kaydırma ile uyarlanıyor. Kategori/zaman şeması bizim "plan" çıktımıza model olabilir |
| **MovieContentFilter** (`.mcf` formatı), `jacob-willden/movie-content-filter-extension`, `rdp/sensible-cinema` | Açık kaynak | Elle yazılmış kesme/susturma listeleri | Hepsi insan küratörlü. Site (moviecontentfilter.com) şu an çözülmüyor, proje büyük ihtimalle ölü |
| **VidAngel, ClearPlay** | Ticari | İnsan etiketçilerin yazdığı filtreler (kategori: nudity, sex, kissing, immodesty...) | Sektörün kendi tercihi: otomatik değil, insan. Bize düşen ders: **otomatik çıktı insan tarafından gözden geçirilebilir bir plan olmalı** (bizdeki odak/kart aracı bunun karşılığı) |
| **MuviSafe** (Chrome, ticari) | "AI-generated filters" ile atlama veya bulanıklaştırma | Kapalı | Yöntem açıklanmıyor |
| **Movceem** (iOS) | Uygunsuz sahneden 10-15 sn önce uyarıyor | Kapalı, insan verisi | Kesmiyor |
| **Kahf Tube / Kahf Guard / Sitr** | Müslüman odaklı "helal filtre" | Kapalı, video düzeyinde (tüm videoyu engelleme) | Sahne düzeyinde atlama yapan Müslüman odaklı açık bir araç bulunamadı. Kahf Tube'a "haram videoları filtrelemedi" yorumu var |
| `adeel-raza/profanity-filter` vb. | Ses/küfür | Altyazı/ASR | Görsel değil, ama ses kesme mantığı benzer |

Ortak başarısızlık nedenleri (kaynaklardan ve mimariden çıkan):
1. **Hafif romantik içerik kör noktası**: tüm açık NSFW modelleri porno/çıplaklık için eğitilmiş. Öpüşme,
   sarılma ve yatakta konuşma bunlarda "safe" çıkar. Bu proje tam bu kategorileri istiyor, yani
   kendi sondamız şart.
2. **Bağlam yanlış pozitifleri**: mayo, spor, plaj, tıbbi görüntü, sanat. PureFrame bunları ayrı katsayı
   ve profillerle çözmek zorunda kalmış.
3. **Karanlık, küçük ve uzak kareler**: gerçek filmlerde yatak sahneleri çoğu zaman karanlık çekiliyor. NudeNet
   karanlıkta zayıf. Karo yakınlaştırma veya parlaklık normalizasyonu gerekiyor.
4. **Zaman sınırı**: tek karede eşik koymak sahnenin başını ve sonunu kaçırıyor. Ziai segmentör, PureFrame
   ise çekim düzeyinde birleştirme kullanmış.
5. **Ölçek ve alan farkı**: 100 filmle eğitilen model başka filmlerde ne kadar genelleşir bilinmiyor
   (IEEE Spectrum).

---

## 3. Çekim sınırı: TransNetV2'ye geçmeye değer mi?

**Evet, değer.** Maliyeti çok düşük, dönüşü yüksek.

- Model: TransNetV2 (Souček & Lokoč 2020, `github.com/soCzech/TransNetV2`, **MIT**, kod + ağırlık).
- ONNX: `elya5/transnetv2` → `transnetv2.onnx` **31.3 MB**, MIT. `edgetools/transnetv2` bunun birebir
  kopyası ve kartı I/O'yu belgeliyor. Giriş `float32 [1,100,27,48,3]` (48×27 RGB, 0-255, graf kendisi
  /255 yapıyor). İki çıkış `[1,100,1]`: tek-kare kesme olasılığı ve geçiş içi (dissolve/fade) olasılığı.
  Sigmoid uygulanmış halde geliyor. Pencere 50 kare kayıyor, iki yanda 25 kare bağlam var, her pencerede ortadaki 50 kare tutuluyor.
- PyPI `shot-detection` paketi aynı modeli ONNX ile sarıyor (FP16 modeli ilk çalıştırmada indiriyor).
  Bakımı doğrulanmadı, kendi döngümüzü yazmak 40 satır.
- Neden basit kare farkından iyi: gerçek filmde **yavaş geçişler** (dissolve, fade-to-black) ve
  flaş/patlama/hızlı kamera hareketi yaygın. Kare farkı ilkinde sınırı kaçırıyor, ikincisinde sahte kesme
  üretiyor. Romantik sahneler sıkça dissolve ile girip çıkar, bu da atlamanın başı ve sonu için
  doğrudan önemli. Yayımlanan F1 değerleri ClipShots, BBC ve RAI veri setlerinde PySceneDetect tarzı
  eşik yöntemlerinden açıkça yüksek (makale, arXiv:2008.04838).
- Maliyet: 48×27 girdi, saatlik bir film için saniyeler ile dakikalar arası, VRAM ihmal edilebilir. Kod
  decode sırasında küçültülmüş kareyi zaten alabiliyor.
- Dikkat: animede kopya kare ve kısmi değişim mantığı ayrıydı. Gerçek modda TransNetV2'yi birincil
  yap, mevcut farkı yedek veya sağlık kontrolü olarak tut. Geçiş içi karelerde (many-hot > 0.5) atlamayı
  geçişin dışına kadar genişlet.

---

## 4. Doğrulama için zaman damgalı gerçek veri kaynakları (yalnız tanım, kazıma yok)

| Kaynak | Ne içeriyor | Zaman damgası | Erişim / kısıt | Değeri |
|---|---|---|---|---|
| **IMDb Parents Guide** (resmi toplu veri, `developer.imdb.com` parentsGuide sözlüğü) | Kategori (Sex & Nudity...) + şiddet derecesi. Mart 2025'ten beri "advanced" sürümde serbest metin sahne açıklamaları | Yok (metin bazen "around the 40-minute mark" der) | Lisanslı (AWS Marketplace, imdb-licensing-support). Site kazıması kullanım şartlarına aykırı | Film düzeyinde **var/yok ve şiddet** doğrulaması: "bu dizide öpüşme var" deniyorsa bizim sistem en az bir öpüşme bulmalı |
| **Kids-In-Mind** | SEX/NUDITY, VIOLENCE/GORE, LANGUAGE için 0-10 puan ve çok ayrıntılı sahne sahne metin | Genelde yok, sahne sırası var | Telifli site, API yok | Elle karşılaştırma için en ayrıntılı metin. Sayım bazlı geri çağırma kontrolü ("metinde 6 öpüşme var, biz kaç tane bulduk") |
| **DoesTheDogDie** | 60-70+ tetikleyici konu (cinsel içerik dahil), oy ve yorum | Yorumlarda bazen var | API var (anahtarla). Kullanım şartlarına bak | Zayıf. Var/yok sinyali |
| **VideoSkip Exchange** (videoskip.org/exchange) | Topluluğun yazdığı skip dosyaları (zaman aralığı + kategori) | **Var** | Açık paylaşım, dosya lisansı belirsiz | **Zaman damgalı ve kategorili tek açık kaynak.** Aynı kurgu sürümünde (kaydırma ayarıyla) sahne düzeyinde doğruluk/geri çağırma ölçülebilir. Kapsam sınırlı, popüler filmler var |
| **VidAngel / ClearPlay filtreleri** | Profesyonel, kategori başına zaman aralıkları | Var | Kapalı ve ticari, dışa aktarılamıyor | Kullanılamaz |
| **MovieContentFilter (.mcf)** | Açık format, zaman aralığı + kategori + seviye | Var | Site erişilemiyor, arşivde olabilir | Archive.org'da kalıntı varsa küçük bir doğrulama seti |
| **SenBen / MECD** | Kare düzeyi etiket (157 film) | Kare | Araştırma lisansı, kapılı | Kare sınıflandırıcıyı (sonda) doğrulamak için. Sahne zamanı vermez |
| **Altyazı (SDH)** | "[kissing]", "[moaning]", "[water running]" gibi ses betimlemeleri | **Var** (SRT zamanları) | Filmle birlikte gelen altyazı. Yalnız SDH/CC sürümünde bulunur | Ucuz, kendiliğinden zaman damgalı zayıf etiket. Hem doğrulama hem çalışma anında ek sinyal olarak kullanılabilir. Projede softsub işleme zaten var |

Önerilen doğrulama düzeni: 3-5 bölümlük ana akım bir dizi seç. (a) Kids-In-Mind veya IMDb metninden sahne
listesini elle çıkar, (b) varsa VideoSkip dosyasıyla zamanları hizala, (c) SDH altyazıdaki
`[kiss*]`/`[moan*]` etiketlerini ekle. Bizim kesme planıyla sahne düzeyinde geri çağırma (kaçan sahne,
en kritik metrik) ve yanlış atlama süresi (dakika/saat) ölç. Mevcut checkpoint ve karar farkı
düzeni aynen kullanılabilir.

---

## 5. Öneri (somut boru hattı)

1. **Çekim**: TransNetV2 ONNX (`elya5/transnetv2/transnetv2.onnx`). Kesme > 0.5, geçiş bölgeleri ayrı tutulur.
2. **Kare örnekleme**: çekim başına 3-5 kare (uzun çekimde 1 kare/sn).
3. **Görüntü gömmesi**: SigLIP2. Başlangıçta `siglip2-base-patch16-256` fp16 (186 MB) ile hızlı dene,
   doğruluk yetmezse `siglip2-so400m-patch14-384` vision fp16 (857 MB, 8 GB VRAM'e TensorRT fp16 ile sığar).
   Gömmeler önbelleğe yazılır, eşik veya sonda değişince yeniden analiz gerekmez.
4. **Sınıflandırma**: etiket başına lojistik sonda (öpüşme, yakınlık, elleme/üstüne yatma, banyo/duş, yatak
   sahnesi, beden odaklı çekim, mayo/plaj). İlk sürüm sıfır-atış istemlerle çalışır, etiket toplandıkça sondaya geçilir.
5. **Yardımcılar**: NudeNet 640m (çıplaklık + karakter karartma tarafı için zaten kutu veriyor),
   Places365 ResNet18 (bağlam). İstenirse CLAP ses (yalnız aday çekimlerde, PureFrame'deki gibi kapılı).
6. **Hareket ikinci görüşü** (isteğe bağlı, yalnız sınırdaki çekimlerde): X-CLIP video kulesi veya VideoMAE-K400 `kissing`.
7. **Zaman**: çekim düzeyinde karar + komşu çekim histerezisi. Diyalog çekim/karşı çekimle bölünen öpüşme
   sahnesi için "aynı sahne" birleştirme (yüz/kişi kimliği sürekliliği).
8. **İnsan gözden geçirmesi**: plan JSON + odak kartı (VideoSkip, VidAngel ve PureFrame'in hepsi düzenlenebilir plana varmış).

## 6. Riskler

- **Lisans**: NudeNet AGPL-3.0, dağıtırsan kaynak açma yükümlülüğü doğar (kişisel ve offline kullanımda sorun yok).
  VideoMAE üst ağırlıkları CC-BY-NC olabilir. SenBen ve MECD yalnız araştırma amaçlı. SigLIP2, TransNetV2,
  X-CLIP ve Places365 serbest lisanslı (Apache/MIT).
- **Doğrulanmamış topluluk exportları**: `imbcmdth/xclip-onnx` ve `elya5/transnetv2` az indirilmiş. Yüklerken
  çıktıyı bilinen bir klipte makul mü diye kontrol et (TransNetV2 için elle sayılmış kesmeler yeterli).
  onnx-community SigLIP2 exportları transformers.js içindir. Python ORT'de giriş adları ve ön işleme
  (`preprocessor_config.json`: normalize mean/std 0.5, boyut) elle uygulanmalı. `model.onnx` 1.2 MB
  göründüğü yerde ağırlık harici veri dosyasında.
- **Sıfır-atış kalibrasyonu**: istem duyarlılığı yüksek. Sonda olmadan yakın konuşma, dans ve sarılma öpüşme
  sanılır (yanlış atlama). Karanlık yatak sahneleri ise kaçar (kaçan sahne, daha kötü olanı).
- **Alan farkı**: Kinetics "kissing" ve "taking a shower" YouTube amatör kliplerinden öğrenilmiş, sinema
  ışığı ve kadrajı farklı.
- **VRAM ve hız**: so400m-384 + NudeNet + TransNetV2 aynı GPU'da. Sırayla yükleme ve tek GPU işi kuralı
  geçerli. Çekim başına az kare örneklemek hızın anahtarı.
- **Kültürel eşik**: ticari filtreler "kissing" kategorisini genelde hafif sayar. Bu projede öpüşme ve
  romantik yakınlık katı. Hazır derecelendirmeler (IMDb "Mild") bizim eşiğimiz için yetersiz geri çağırma
  sınırı olarak düşünülmeli, üst sınır olarak değil.

## Kaynaklar

- HF API dosya listeleri: `onnx-community/siglip2-*-ONNX`, `imbcmdth/xclip-onnx`, `qualcomm/Video-MAE`,
  `elya5/transnetv2`, `edgetools/transnetv2`, `mlboydaisuke/Places365-ResNet18-OpenVINO`,
  `AdamCodd/vit-base-nsfw-detector`, `Xenova/clap-htsat-unfused`, `Xenova/clip-vit-large-patch14`
- Kinetics-400 etiketleri: `MCG-NJU/videomae-base-finetuned-kinetics/config.json` (id2label)
- Places365 kategorileri: `github.com/CSAILVision/places365/categories_places365.txt`
- NudeNet: `github.com/notAI-tech/NudeNet` (AGPL-3.0), release v3.4-weights
- Ziai 2019: https://arxiv.org/abs/1906.01843 ; IEEE Spectrum "AI learns how to pucker up from Hollywood"
- SenBen: https://arxiv.org/abs/2604.08819 , https://huggingface.co/datasets/fcakyon/senben
- TransNetV2: https://arxiv.org/abs/2008.04838 , https://github.com/soCzech/TransNetV2
- PureFrame: https://pypi.org/project/pureframe/
- VideoSkip: https://addons.mozilla.org/addon/videoskip/ , github.com/fruiz500/VideoSkip-extension
- IMDb parentsGuide: https://developer.imdb.com/documentation/bulk-data-documentation/data-dictionary/parentsGuide/
- İçerik moderasyonu listesi: https://github.com/fcakyon/content-moderation-deep-learning
