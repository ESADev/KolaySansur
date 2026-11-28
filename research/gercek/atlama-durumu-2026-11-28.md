# Atlama durumu — 1. gün sonu (2026-11-28 23:20)

## Varsayılan ayarlar (kolaysansur/video.py)
| Bayrak | Değer | Not |
|---|---|---|
| DEVAM_SIM / DEVAM_KOPRU | 0.93 / açık | karşılıklı çekim köprüsü (HotD kaçan 70 → 28) |
| VLM_OPUS | 0.5 | öpüşme (GoT 4/6 → 5/6) |
| VLM_YATAK | 0.3 | yatak/örtü altı (korpus kaçan 943 → 776); GoT 46:59 evli çift sarılı sahnesi kullanıcı kararı |
| VLM_IC | kapalı | iç çamaşırı/mayo — kullanıcı kararı |
| MEKAN_SIM, SES_SIM, YAY_BIRLIKTE | kapalı | yayılım ailesi reddedildi (fazla ≥ kazanç) |
| JOY_SEX_GATE, JOY_MALE_SHOT | kapalı | reddedildi |
| disref (VideoSkip) | VLM_HIZALA açık, ic_tepe, sözlü HARIC | liste varsa birleşik |

## Ölçüm (dış liste KAPALI, sistemin kendi kararı)
| Küme | Yakalanan | Kaçan | Fazla |
|---|---|---|---|
| GoT S01E01 (tam) | 5/6 | 10 sn | 134 sn (65 sn'si yatak sorusu) |
| The Boys S01E01 (tam) | 2/4 | 61 sn | 40 sn |
| HotD (klip) | 4/4 | 4 sn | 38 sn |
| Spartacus (klip) | 3/3 | 0 sn | 98 sn |
| Korpus (158 olay, zayıf hizalı filmler hariç) | 96/158 | 1998/5406 sn (%37; 140 sn kullanıcı kararı sınıfı) | uzak fazla 1028 sn |

Liste varken (VideoSkip birleşik) kaçan bunların çok altında; bu tablo listesiz en kötü durumdur.

## Bilinen kaçan sınıfları (çözümsüz)
1. Görsel kanıtı olmayan/örtülü sahneler — Blade Runner 2049 tek başına 774 sn (toplamın ~%40'ı).
2. Arka planda küçük içerik (kulüp dansçıları, pencere, laptop ekranı) — kişi kırpığı denendi, küçük kazanç.
3. Kaba liste pencereleri (About Time: iki liste aynı sahneyi %100 ve %32-75 ölçüyor) — ölçüm gürültüsü.
4. Seviye-1 dokunmalar, iç çamaşırı (kullanıcı kararı).

## Uzak fazla
En büyükleri (Clockwork Orange 183, Flash Gordon 124, Allied 103) çoğunlukla `ciplaklik` sebebi: listelerin
yazmadığı çıplak sanat/heykel/banyo gibi gerçek içerik olabilir; kullanıcının hassasiyetiyle "fazla" sayılmayabilir.
Doğrulamak için ızgara denetimi gerekir (sonraki iş).

## Reddedilen denemeler (1. gün)
Dilimli NudeNet 3×3, MEKAN_SIM 0.85, SES_SIM 0.8/0.7, YAY_BIRLIKTE (0.8, 0.7), kişi kırpığı + CLAHE — ayrıntı
research/gercek/yontem-arastirmasi-2026-11-27.md.

## Kullanıcı kararı bekleyenler (inceleme sayfasında yazılı)
yatak_sarili, ic_camasiri, kulup_arka, erkek_ic.

## Sıradaki (atlama)
Çok kareli VLM (GPU, yalnız aday sahneler) — örtülü/arka plan sınıfları için; uzak fazla ızgara denetimi.
