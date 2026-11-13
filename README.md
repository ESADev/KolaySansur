# KolaySansur

Anime bölümlerini önceden analiz edip İslami hassasiyete göre sakıncalı karakterleri ve sahneleri
sansürler. Gençlerin güvenle izleyebilmesi için.

- **Sakıncalı karakter** → yüzü hariç tüm vücudu siyaha boyanır (sahne boyunca).
- **Sakıncalı sahne** → kategoriye göre ya **atlanır** (görüntü + ses kırpılır: öpüşme, yakınlaşma,
  banyo) ya da **bulanıklaştırılır** (yakın temas; şüpheli rating'de ses de kapatılır).

Model seçimi ve gerekçeler: [`KARARLAR.md`](KARARLAR.md). Araştırma: [`research/`](research/).

## Kurulum

Python 3.10–3.13, `ffmpeg`/`ffprobe`. NVIDIA GPU önerilir (CUDA kütüphaneleri pip ile gelir).

```bash
uv venv --python 3.12 .venv && source .venv/bin/activate
uv pip install -e .
```

Modeller ilk çalıştırmada Hugging Face'ten indirilir (~1,5 GB).

## Kullanım

İki aşama: analiz bir kez yapılır (yavaş), seviye değişince yalnız render tekrarlanır (hızlı).

```bash
kolaysansur analyze bolum01.mkv -w work/bolum01
kolaysansur render work/bolum01 -l orta -o bolum01_sansurlu.mp4
kolaysansur render work/bolum01 -l kati -o bolum01_kati.mp4    # modeller yeniden çalışmaz
kolaysansur image kare.jpg -l kati -o kare_sansurlu.jpg          # tek görsel, hata ayıklama
```

### Seviyeler (birikimli)

| Seviye | Karakter | Sahne |
|---|---|---|
| `hafif` | çıplaklık; iç çamaşırı, mayo/bikini, havlu, gecelik altı; dekolte, yan/alt göğüs, göğüs/kalça açan kesikler, kalçayı açan önlük/yırtmaç (`pelvic_curtain`, `hip_vent`), leotard/bunny, pantyshot, şeffaf/ıslak kıyafet; erkekte çıplaklık ve iç çamaşırı | öpüşme (her tür), sarkıntılık, üstüne çıkma, banyo/kaplıca/duş → **atlanır**; `explicit` → atlanır, kesin `questionable` → bulanık + sessiz |
| `orta` | + göbek, crop top, mini etek, şort, uyluk, dar/vücuda oturan kıyafet (bodysuit, skin_tight), sırtı açık, straplez, omzu açık, gecelik, yırtık kıyafet; erkekte mayo/şort | + yanaktan/alından/elden öpme |
| `kati` | + açık omuz/kol/bacak, kolsuz, kısa kol, köprücük kemiği, çorap/tayt, büyük göğüs vurgusu; erkekte üstsüzlük, kaslı gövde | + sarılma, çift sahneleri (bulanık) |

Etiket listeleri, eşikler ve kategori → aksiyon eşlemesi: [`kolaysansur/rules.py`](kolaysansur/rules.py).

### Çıktılar (`work/` klasörü)

| Dosya | İçerik |
|---|---|
| `analysis.json` | Ham model skorları: sahneler, sahne örnekleri, karakter izleri, kareler |
| `masks/` | Karakter maskeleri (küçültülmüş etiket haritası) |
| `decision_<seviye>.json` | Hangi karakter/sahne neden sansürlendi |
| `censors_<seviye>.json` | Sahne sansürleri **GuvenliIzle formatında** (`start`, `end`, `action: skip/blur`, `mute`). Orijinal videonun zaman çizelgesine göredir; GuvenliIzle editörüne aday olarak alınabilir. |

## Nasıl çalışır

1. **Sahne kesmeleri** kare farkıyla bulunur; anime'de tekrar eden çizimler (2–3 kare) atlanır.
2. Her farklı karede **karakterler ayrılır** (AnimeInsSeg) ve **kafalar** bulunur. Karakterler sahne
   içinde maske örtüşmesiyle izlenir.
3. Sahne başında, yeni karakter girince ve her 6 karede bir **etiketleme**: kare için rating +
   sahne etiketleri, her karakter için (beyaz zemine kırpılmış) kıyafet etiketleri + booru_yolo bölgeleri.
4. **Karar** (render sırasında): bir karakter izi örneklerinden birinde bile sakıncalıysa tüm iz
   boyunca karartılır; segmentasyonun kaçırdığı kısa boşluklar (≤8 kare) son maskeyle doldurulur.
   Sahne de aynı şekilde: bir örnekte tetiklenirse sahnenin tamamı.

Hız (RTX 4070 Laptop): segment ~0,23 sn/kare, etiketleme ~0,1 sn/karakter. 24 dakikalık bölüm
kabaca 1–1,5 saat.

## Bilinen sınırlar

- Eşikler şimdilik test görselleriyle ayarlandı; gerçek bölümlerle ayarlanmalı.
- Kafa kutusu dışına taşan saç uçları da karartılır.
- Çok küçük (uzak plan) karakterler kaçabilir.
- Karakterin cinsiyeti tagger'ın `1girl`/`1boy` etiketinden çıkarılır; belirsizse kadın kuralları uygulanır.

## Değerlendirme (kural ayarı)

```bash
python tools/fetch_bangumi.py                      # BangumiBase karakter önizlemeleri → data/eval/bangumi
python tools/fetch_zip_sample.py URL data/eval/frames/<seri> -n 150   # büyük zip'ten rastgele bölüm kareleri (HTTP Range)
python tools/eval.py data/eval/bangumi data/eval/frames -o out/eval   # her seviyede karar + kontak sayfaları
```

Model çıktıları `data/eval/cache`'e yazılır; kural/eşik değişince yalnız karar yeniden hesaplanır (saniyeler).
Son ölçüm (658 karakter görseli / 720 bölüm karesi): hafif 56 / 22, orta 87 / 42, katı 160 / 130 sansür.
