# Gerçek mod — kullanıcı geri bildirimi ve plan (2026-11-26 sabah)

Kullanıcı: "dediğim her şeyi planına not et acele etmeden emin adımlarla ilerle testlerini yapa yapa".
Her madde: kullanıcının sözü → kök neden → durum. Test klibi: `~/Videos/gercek/klipler/mentalist_0-8dk.mkv`,
analiz `out/gercek/mentalist_klip`, odak listesi `out/gercek/odak/mentalist.json`.

## 1. Tesettür: arkası dönük / kısmi görünen kadınlar sansürsüz
- 0:18 Lisbon arkadan yürürken açık (iz 216). 0:49 kalabalıkta sırtı dönük kadınların saçı açık (iz 460, 464,
  465). 2:43 kısmi sırt, takip kaybı (iz 637). 3:11 arkası dönük kadın ara sahnede açık.
- Kök nedenler (üçü birden):
  a. JoyTag sırttan kırpıma `no_humans` 0.3-0.44 → kişi eleniyor. ✅ gercek/prep.py: atılıyor.
  b. Kafa dedektörü sırttan kafayı kaçırıyor → kafasız iz eşiği. ✅ video.decide: tesettürde head_ok.
  c. Yüzsüzken JoyTag cinsiyeti güvenilmez (kadına 1boy 0.6-0.8). ⏳ Kuralla zorlamak işaretli izi 112 → 553
     yaptı (sırtı dönük erkekler de kararıyor), 460/464 yine kaçtı. Bedenden cinsiyet modeli araştırılıyor
     (yaya nitelik tanıma PA-100K / CLIP sıfır atış). Model gelince prep.py'deki JoyTag kuralı yerine geçecek.
- Test: odak kesitlerinde bu dört an + erkeklerin gereksiz kararmadığı.

## 2. Tesettür yüz maskesinde boyun ve saç görünüyor (2:41 kadın, ekran görüntüsü)
- Kök: eksen kırpması yalnız boyuna (-1.25..1.85) idi; şakak saçı ve çene altı açık kalıyordu.
- ✅ faceparse.py: göz-ağız eksenine bağlı yüz elipsi (ELL_C 0.28, ELL_A 1.42, ELL_B 1.12). Önden/profil/aşağı
  bakan 5 yüzde denendi. Kalan: yüzün üstüne düşen ince saç teli.

## 3. 3:40 gereksiz sahne atlaması
- ✅ Eski render'daydı (tek kare explicit 0.91). SCENE_MIN_HITS=2 ile güncel kararda sahne yok. Odak kesitiyle
  doğrulanacak.

## 4. Yüz titremesi (0:31 kalabalık)
- Kullanıcı önerisi: yüz maskesine de Cutie yayması. Kök: 40-60 px yüzlerde ayrıştırma kareden kareye farklı
  (ardışık IoU çoğu kez < 0.3, ara ara boş), dedektör ara ara kaçırıyor.
- ⏳ Değerlendirme / öneri: bkz. sohbet; ölç → seç → odakta test.

## 4b. Odak videosu geri bildirimi (out/gercek/odak/mentalist_kadin.mp4, kullanıcı izledi)
- 1. sahne: adamın taşıdığı kamera karartılmış.
- Odak videosu 0:23: camda bir şey karartılıyor.
- 4. sahne sonu: arkası dönük Patrick Jane kadın sanılmış.
- Şüphe: prep.py geçici kuralı (yüzsüz → kadın, no_humans atıldı). Jane → bedenden cinsiyet modeli.
  Kamera/cam → yanlış kişi segmenti artık elenmiyor; kişi güveni (RTMDet skoru, kafa, SigLIP "person" yok?)
  ile ayrı bir güvence gerek.
- ✅ SigLIP2-so400m bedenden cinsiyet (gercek/gender.py, ajan ölçümü: yüzsüz kadın kaçırma %0, erkek doğru %88;
  iz 464 kadın sanılmıştı, erkek muhabir). Eski analize tools/gercek_cinsiyet.py ekler (Mentalist 40 sn).
- ✅ Kafası hiç görülmeyen ve skoru < 0.02 iz kadın sayılmaz (parça/el/kâğıt/kamera). İşaretli iz 553 → 206.
  Kayıp: 445 (koyu saçlı ense, kafa hiç bulunmamış).
- SigLIP kişi/kişi değil (kadın+erkek ortalaması) ayırmadı, denendi.

## 4c. v3 odak (out/gercek/odak/mentalist_kadin_v3.mp4) — kendi kontrolüm
- Kaçan: karşı çekimde kadrajın kenarındaki bulanık kadın omzu. 2:45: RTMDet hiç kişi bulmamış. 3:45 (iz 678):
  kafasız, skor −0.004 → "kafasız parça" kuralına takıldı. Çözüm adayı: omuz üstü çekimde karşı çekimin kadını
  (aynı sahnede yüzü görülen kadın + kadraj kenarında kafasız büyük parça) → kadın. ⏳

## 5. Bellek (GoT render OOM) — ✅
- tesettür face_hold birikmesi; Packed zlib; Cutie yaymada uzun çekim (6672 kare) kareleri → PNG/uint8/üreteç;
  yayma önbelleği 10 dk'da bir diske. GoT kuyruğu DUR ile durduruldu, kararlar oturunca yeniden.

## Sonra (kullanıcı: "en son")
- Kötü +18 sahne atlama ayarı (The Boys vb.), ses analizi.
