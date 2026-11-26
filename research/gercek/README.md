# Gerçek mod (canlı çekim film/dizi): model seçimi

Tarih: 2026-11-25. Ayrıntılı araştırma raporları bu klasörde:

- [`kisi-yuz-kimlik.md`](kisi-yuz-kimlik.md): kişi segmentasyonu, yüz/kafa, cinsiyet/yaş, kimlik
- [`ciplaklik-kiyafet.md`](ciplaklik-kiyafet.md): açık bölge tespiti, kıyafet öznitelikleri, kare NSFW puanı
- [`sahne-ve-onceki-isler.md`](sahne-ve-onceki-isler.md): öpüşme/banyo sahnesi, kesme tespiti, benzer projeler

## İlke

Anime modunda oturan kurallar (rules.py, decide.py, video.py) olduğu gibi kullanılır. Değişen yalnız analiz:
her anime modelinin yerine gerçek görüntüde çalışan bir muadil konur. Muadil çıktısını anime modelinin biçimine
çevirir, kurallar fark etmez.

## Seçilen modeller

| Anime modeli | Görev | Gerçek mod muadili | Lisans | Dosya |
|---|---|---|---|---|
| AnimeInsSeg (RTMDet + ISNet) | kişi maskesi | RTMDet-Ins m, COCO person (`tori29umai/rtmdet-ins-onnx-person-masks`) | Apache-2.0 | `rtmdet_ins_m_person.onnx` |
| WD EVA02 tagger | kıyafet/sahne etiketleri | **JoyTag** (`fancyfeast/joytag`): danbooru sözlüğü, fotoğrafla da eğitilmiş. Kural etiketlerinin 203/227'si sözlükte | Apache-2.0 | `joytag.onnx` |
| booru_yolo | açık bölge kutuları | NudeNet v3.4 640m → `boob/ass/nopan/bust/butt/belly` | AGPL-3.0 | `nudenet_640m.onnx` |
| dbrating | kare puanı | Freepik nsfw_image_detector (neutral/low/medium/high → general/sensitive/questionable/explicit) | MIT (ONNX portu: sitatech) | `freepik_nsfw_fp16.onnx` |
| head_detect (anime) | kafa kutusu | `deepghs/real_head_detection` head_detect_v0_m_yv11 | (belirtilmemiş) | HF önbelleği |
| detect_faces (anime) | yüz (render'da yüz açma) | SCRFD-10G (insightface buffalo_l) | non-commercial | `isf_det_10g.onnx` |
| CCIP | kimlik (iz bölme, kimlik yayma, yanlış kesme) | ArcFace w600k_r50, 5 noktayla hizalı yüz | non-commercial | `isf_w600k_r50.onnx` |
| (yok) | cinsiyet/yaş | insightface genderage: yüz görünürken JoyTag'in 1girl/1boy'unu düzeltir; yaş < 13 → `child` | non-commercial | `isf_genderage.onnx` |

Modeller ilk kullanımda `models/gercek/` altına iner (`kolaysansur/gercek/models.py`).

| (yok) | tesettür yüz maskesi | BiSeNet ResNet18 face parsing (CelebAMask-HQ 19 sınıf, `yakhyo/face-parsing`) | MIT kod / CelebAMask-HQ non-commercial | `faceparse_bisenet_r18.onnx` |

## Gerçek moda özgü kurallar

- **Tesettür (`kadin` seviyesi):** yalnız yüz açılır: cilt, kaş, göz, burun, dudak. Saç, kulak, boyun kararır
  (`gercek/faceparse.py`). Maske göz–ağız ekseninde alın üstü ile çene altında kesilir; eksen yüzle döner,
  profilde de çalışır. Yüz maskeleri kafa kutusuna bağlanmadan açılır, çünkü dev yakın planda kafa dedektörü
  kafayı bulamıyor. Alt seviyelerde (yalnız kötü giyinenler) kafa anime'deki gibi saçla açılır: uygun
  giyinenin saçı zaten görünüyor.
- **Sahne kanıtı tekrarı:** bir sahne sebebi (rating, öpüşme...) çekim ±5 sn içinde en az 2 örnekte görülmeli
  (`GercekBackend.SCENE_MIN_HITS`). Mentalist'te tek geçiş karesi explicit 0.91, iki erkeğin ensesi kiss 0.63
  çıktı; ikisi de tek örnekti.
- **Bilinen sorunlar:** alna düşen saç tutamı yüzle birlikte açılabiliyor. 40 px'ten küçük ve karanlıkta aşağı
  bakan yüzlerde maske boş çıkıyor; yüz kararıyor, bu güvenli yöndeki hata.

## Ertelenenler (araştırmada önerildi, şimdilik gerek görülmedi)

- **TransNetV2** kesme tespiti (`elya5/transnetv2`, MIT, 31 MB): yumuşak geçişleri (dissolve) yakalar. Kare farkı
  kesme dedektörü şimdilik yeterli göründü; romantik sahne geçişlerinde sorun çıkarsa eklenecek.
- **MiVOLO v2** yüzsüz beden cinsiyeti: torch ile ONNX'e çevirme gerektiriyor; ağırlıklar CC-BY-NC.
- **SigLIP2 + kendi etiketli kümeyle linear probe** öpüşme/yakınlaşma için: JoyTag'in `kiss` etiketi yetmezse.
- **Lisans temiz kimlik/yüz**: AuraFace (Apache) + YuNet (MIT), dağıtım gerekirse.

## Lisans notu

insightface modelleri yalnız ticari olmayan araştırma kullanımına izin verir; NudeNet AGPL-3.0. Kişisel offline
kullanımda sorun yok. Ürün olarak dağıtılacaksa muadillere geçilmeli (yukarıda).
