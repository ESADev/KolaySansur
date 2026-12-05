# Erkek avret bandı (gerçek mod) — kurallar ve ayarlar

Kod: `kolaysansur/gercek/avret.py` (`Serit`). Erkek ve kız/kadın dışındaki herkes için göbek–diz bölgesi karartılır.
Kadın olarak işaretlenen kişi zaten tamamen karartılır (`video.decide`), bu belge onu kapsamaz.

İlke: **kaçan, fazladan kötüdür.** Belirsizlikte bant konur. Bir kural bandı kaldırıyorsa güçlü kanıt ister.

## Akış

1. **Poz şeridi**: kişinin vücut noktalarından (kalça, diz) bel–diz şeridi çizilir ve kişinin maskesiyle kesilir.
   Kalça görünmüyorsa sırayla şu yollar denenir: aynı çekimden kalçalı poz taşınır (`KALCA_TASI`), omuzdan kalça tahmin
   edilir (`OMUZ_GOVDE`, yalnız kadraj belden kesiyorsa), ya da JoyTag kalça/iç çamaşırı görüyorsa izin tüm maskesi kullanılır.
2. **Açıklık**: şerit yalnız "açık" kişiye konur. Kanıt olarak çıplak gövde/iç çamaşırı etiketi, VLM `ic` sorusu ve
   aynı çekimdeki diğer izler (bağlam) kullanılır.
3. **Kıyafet sahnesi** (`KIYAFET_*`): kıyafet durumu karaktere × sahneye aittir, tek çekime değil. Tohum çekimler şunlardır:
   VLM `ic` ≥ 0.5 olan çekim, ya da iç çamaşırı ortancası ≥ 0.3 olan (≥ 3 örnekli) iz. Aralarındaki boşluk ≤ 90 sn ise
   aradaki bütün çekimler kıyafet aralığıdır. En az iki tohumlu aralıkların uçları 15 sn genişler. Aralıktaki izler son
   çare yoluna (`tam_yedek`) girer: poz yoksa bel altının tamamı ya da baş hariç maske karartılır.
4. **Giyinik vetosu** (`GIYINIK_VETO`): ≥ 3 örnekli izde giyinik imzası varsa bant hiç konmaz. İmza şunlardan biridir:
   yelek / kırmızı yelek ≥ 0.2, kot ≥ 0.2, kırmızı gömlek ≥ 0.105, pantolon ≥ 0.4, ya da `vlm_pantolon.json`
   kırpımlarının ≥ %75'i ≥ 0.8. İstisna: VLM `ic_gor` ≥ eşik olan çekim (giyinirken görünen iç çamaşırı).
   1-2 örnekli izde imza gürültüdür: alevin kırmızısı "kırmızı gömlek", karanlık ön cam "pantolon" okunuyordu.
5. **Kayıp iz taşıma** (`SERIT_KAYIP`, 16 kare): son çare yolundaki ≥ 3 örnekli iz çekim içinde kaybolursa son bandı
   son hızıyla kaydırılıp hafifçe büyüyerek taşınır (dedektör alevin içinde koşan kişiyi kaybediyordu).

## Atlamalar (VideoSkip / disref)

- `WORK/disref/*.skp` ya da katalogdan bulunan VideoSkip listesindeki cinsellik/çıplaklık aralıkları atlanır.
- `(verbal)` etiketli girdiler atlatmaz; sözlü içerik `kolaysansur/sozlu.py` hattındadır. Eski davranış: `KS_DISREF_SOZLU=1`.
- **Kullanıcı istisnası**: `WORK/disref_haric.json` = `[[başlangıç_sn, bitiş_sn, "neden"], ...]`. Bu aralıklarla
  örtüşen disref atlamaları uygulanmaz (ör. BB S01E01 21:17 kaba el hareketi, kullanıcı kararı "atlanmasın").

## Ortam değişkenleri

| Değişken | Varsayılan | Etkisi |
|---|---|---|
| `KS_AVRET_KIYAFET_SN` | 90 | Kıyafet tohumları arası en büyük boşluk (sn) |
| `KS_AVRET_GIYINIK_VETO` | 1 | Giyinik vetosu açık/kapalı |
| `KS_AVRET_PANTOLON_VLM` | 0.8 | Pantolon VLM kırpım eşiği (0 = kapalı) |
| `KS_AVRET_SERIT_KAYIP` | 16 | Kayıp iz taşıma süresi (kare, 0 = kapalı) |
| `KS_AVRET_SERIT_TUT` | 6 | Boş şerit karesinde son şeridi tutma (kare) |
| `KS_DISREF_SOZLU` | 0 | 1: VideoSkip "(verbal)" girdileri de atlatır |
| `KS_ORTU_TAMAMLA` | 1 | Örtülen kadın izinin eksik tarafını beklenen genişlikte doldurur |

## VLM soruları (`kolaysansur/gercek/vlm.py`)

| Dosya | Soru | Kim kullanır |
|---|---|---|
| `vlm.json` | çekim başına öpüşme / iç çamaşırı (`ic`) / `ic_gor` | karar, kıyafet tohumları |
| `vlm_iz.json` | iz kırpımı "kadın mı" (iki, kadin, kafali, kisa, kafasiz, erkek, yuzlu) | `prep` cinsiyet |
| `vlm_icgor.json` | iz düzeyinde görünen iç çamaşırı | avret |
| `vlm_pantolon.json` | son çare izlerine "uzun pantolon/kot giyiyor mu" | giyinik vetosu |
| `vlm_iz.json` `erkek_yuz` | yüzü belirsiz, bedeni zayıf kadın izi "kadın mı" (`--erkek-yuz`, elle) | `prep`, yalnız `KS_ERKEK_YUZ=1` (A/B bekliyor) |

`yuzlu`: yüzle kadın kararı verilmiş ama beden skoru erkek tarafında olan iz. genderage karanlık yüzde erkeğe kadın
diyebiliyor; kırpımların ≥ %75'i ≤ 0.25 ise iz erkek sayılır.

## Doğrulama

- `tests/test_mantik.py`: saf mantık testleri (disref süzgeci, kullanıcı istisnası, bant kaydırma, giyinik imzası, kıyafet aralığı).
- `tools/bant_regresyon.py`: düzeltilmiş kaçak karelerin altın maskesini ≥ %95 kapatmalı. Yeni kare eklerken pozitif
  kontrol yap: kuralı ortam değişkeniyle kapatınca test o kareyi yakalamalı.
- `tools/odak.py --list research/gercek/geri13_sahneler.json`: kullanıcı geri bildirim sahnelerinin kısa klibi.
- Bilinen sınırlar (hafıza): arkadan uzun saçlı erkek kadın sanılır (fazla tarafı); başkasının arkasında kalan yüzsüz kadın
  kaçabilir; kıyafet aralığında koltuk başlığı ve giyinik oturan kişi de bantlanabilir (fazla tarafı).
