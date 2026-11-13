# KolaySansur — Model ve Mimari Kararları

Tarih: 2026-11-13
Ayrıntılı araştırma: [`research/anime-nsfw-models-2026-11.md`](research/anime-nsfw-models-2026-11.md) (253 sayfa + 84 arama sorgusu)

## Amaç

Gençlerin animeyi güvenle izleyebilmesi için **İslami hassasiyetlere göre** sakıncalı karakterleri ve
sahneleri tespit edip sansürlemek. Ölçü "müstehcenlik" değil, tesettür / avret:
açık omuz, kol, bacak, uyluk, kısa etek, göbek, dekolte, mayo/iç çamaşırı, vücut hatlarını belli eden
dar kıyafet; öpüşme, yakın temas, banyo/kaplıca, fan service açıları.

**Hedef içerik:** normal shounen seriler. Genital içeren (hentai/explicit) içerik kapsam dışı: zaten
izletilmez. Shounen'de en uç durum ara sıra açık meme ucu.

## Sansür yöntemi

Bölge bölge piksel maskesi aramak yerine **karakter bazlı karar**:

> Karakter sakıncalıysa → karakter maskesinden kafa çıkarılır → kalan tüm vücut **siyaha boyanır**.
> Sahne sakıncalıysa (öpüşme, banyo vb.) → tüm kare blurlanır veya aralık atlanır.

Bu yöntem, anime için hazır modeli olmayan konuları (popo/uyluk maskesi, açık ten detektörü, dar
kıyafet detektörü) kapatıyor: bölgeyi bulmak gerekmiyor, karakterin sakıncalı olduğuna karar vermek
yetiyor.

## İlk hedef: offline (önceden işleme)

Canlı tespit sonraki hedef. Önce bölümün tamamı önceden analiz edilir, sansür kararları ve maskeler
kaydedilir, sansürlü video üretilir. Hız sorun olmadığı için en doğru (büyük) modeller seçilir.

## Seçilen modeller (çekirdek)

Hepsi **anime/illüstrasyon üzerinde eğitilmiş**. Gerçek fotoğraf modelleri (orijinal NudeNet,
`deepghs/nudenet_onnx`, COCO/LIP human parsing, AdamCodd ViT) domain shift yüzünden kullanılmaz.

| Görev | Model | Dosya | Lisans |
|---|---|---|---|
| Sahne kapısı (hızlı rating) | `deepghs/anime_dbrating` | `mobilenetv3_large_100_v0_ls0.2/model.onnx` | — |
| Sahne + karakter etiketleri | `SmilingWolf/wd-eva02-large-tagger-v3` | `model.onnx` + `selected_tags.csv` | Apache-2.0 |
| Karakter instance maskesi | `dreMaz/AnimeInstanceSegmentation` | `rtmdetl_e60.ckpt` + `refine_last.ckpt` | MIT |
| Bölge ikinci görüşü (popo, kalça, göğüs, bacak açma) | `deepghs/booru_yolo` | `yolov8s_aa11/model.onnx` | belirsiz (+Ultralytics AGPL) |
| Kafa (yüzü hariç tutmak için) | `deepghs/anime_head_detection` | `head_detect_v2.0_s_yv11/model.onnx` | Ultralytics AGPL |
| Kareler arası takip | Her farklı karede AnimeInsSeg + maske IoU ile iz eşleştirme (SAM 2.1 yerine, bkz. Uygulama notları) | — | — |

Karakter kararı: karakter kırpılıp **tagger'dan** geçirilir (mini etek, açık omuz, göbek, dar
kıyafet, mayo, dekolte, `nipples`, `topless`...). `booru_yolo` tagger'ın kaçırdığını yakalayan ikinci
görüş. Kadın ve erkek karakter için ayrı kural setleri (erkekte diz–göbek arası ve üstsüzlük).

### Yedekler

- Karakter maskesi: `deepghs/anime_person_detection` kutusu + kutu içinde `skytnt/anime-seg`
  (`isnetis.onnx`, tek ön plan) veya kutu ile yönlendirilmiş SAM 2.1.
- Yüz: `deepghs/anime_face_detection` (`face_detect_v1.4_s`), piksel maskesi için Anzhc `Face seg 640 v4 y11n.pt`.
- Ek rating sinyali: `deepghs/eattach_sankaku_rating` (`safe`/`r15`/`r18`, tagger embedding'i üstünde, neredeyse bedava).
- Genç/çocuk karakter sinyali: `deepghs/anime_teen` (doğruluk %75–78, tek başına karar verdirmez).

### Şimdilik kullanılmayanlar ve sebebi

| Model | Sebep |
|---|---|
| Anzhc Breasts Seg v1 / Breast Size det cls | Tüm vücut karartıldığı için göğüs maskesine gerek yok. "Sadece bölgeyi blurla" hafif modu gelirse geri dönülür. |
| `deepghs/anime_censor_detection`, `01miku/anime-nsfw-segm-yolo26` | Yalnız uç durumlara (meme ucu/genital) özel. Shounen'de genital yok; açık göğsü `booru_yolo` (`boob`, `sideb`) + tagger (`nipples`, `topless`) yakalıyor. Testte kaçırma görülürse `anime_censor_detection` geri eklenir (küçük, ucuz). |
| `suzukimain/AnimeSeg` (ten/kıyafet parsing) | Hafif mod için iyi aday ama lisansı yok. |
| Civitai ADetailer modelleri | Giriş/token şart, lisanslar kısıtlı. |
| `deepghs/nudenet_onnx` | Anime uyarlaması değil, gerçek fotoğraf NudeNet'in ONNX dönüşümü. |

## Bölüm işleme akışı

1. **Sahnelere böl** (shot detection). Anime'de çizim 2–3 kare tekrarlanır → tekrarlar ayıklanır.
2. **Sahne taraması:** saniyede 4–6 kare `anime_dbrating` + tagger. Öpüşme/banyo vb. → tüm kare
   blur/atla aralığı.
3. **Karakter taraması:** karakterler ayrılır, her biri tagger + `booru_yolo`.
   Karar karakter + sahne bazında: karakter sahnenin bir yerinde sakıncalıysa **sahnenin tamamında**
   karartılır (gençlere yönelik sistemde kaçırmak, fazla sansürden kötüdür).
4. **Maske:** karakter maskesi sahne boyunca takip edilir, kafa çıkarılır, kenar genişletilir, siyaha boyanır.
5. **Kayıt:** ham skorlar ve maskeler bölümün yanına ayrı dosya olarak kaydedilir; sansürlü video ayrıca
   üretilir. Seviye değişince modeller yeniden çalışmaz, yalnız eşikler değişip video yeniden çizilir.

## Açık karar: lisans

Ultralytics ile eğitilmiş YOLO'lar (`booru_yolo`, deepghs YOLO detektörleri, Anzhc) Ultralytics'e göre
AGPL-3.0 yükü taşır. KolaySansur **AGPL açık kaynak** olursa sorun yok. **Kapalı kaynak/ticari**
olacaksa bu modellerin yerine alternatif gerekir (temiz yol: tagger + dbrating + AnimeInsSeg/ISNet/SAM 2.1).
Prototip aşamasında fark etmez; ürüne geçmeden karar verilmeli.

## Uygulama notları (2026-11-13, ilk prototip)

- **SAM 2.1 yerine kare kare segmentasyon + IoU takibi.** `onnx-community/sam2.1-*-ONNX` dışa aktarımları
  tek görsel içindir, video belleği (propagation) yok. Anime'de çizimler 2–3 kare tekrar ettiği için
  yalnız farklı kareler segmentlenir; işaretli izde ≤8 karelik boşluk son maskeyle doldurulur.
  Titreme görülürse SAM 2 video yayılımı yeniden değerlendirilir.
- **AnimeInsSeg ONNX** (`Faor-Mati/anime-character-segmentation`) kullanılıyor: orijinal `.ckpt`
  pickle (yüklenince kod çalıştırabilir). ONNX yalnız ham head çıktısı veriyor; RTMDet-Ins son işlemesi
  orijinal checkpoint'teki config'e göre numpy ile yazıldı (`kolaysansur/instances.py`).
- **booru_yolo `belly` çıkarıldı:** kapalı bel bölgesi test görsellerinde neredeyse her kadın karakterde
  yüksek skorla çıktı.
- **Sahne aksiyonları** (kullanıcı isteği): yakınlaşma (öpüşme vb.) ve banyo sahneleri **atlanır**
  (görüntü ve ses kırpılır); yakın temas **bulanık**; `questionable` rating **bulanık + ses kapalı**.
  Aksiyon adları GuvenliIzle ile aynı (`skip` / `blur` / `black`), sahne kararları onun formatında
  `censors_<seviye>.json` olarak da yazılır. İki proje ileride birleştirilebilir; şimdilik KolaySansur
  bağımsız çalışır.
- **Karakter karartma videoya gömülür:** piksel maskesi GuvenliIzle'nin dikdörtgen/elips bölgeleriyle
  ifade edilemez.
