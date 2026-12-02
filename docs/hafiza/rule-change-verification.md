---
name: rule-change-verification
description: "KolaySansur'da karar/render kuralı değişince doğrulama yöntemi — tüm analizlerde karar farkı + görsel ızgara + üretilen videodan kare okuma"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 57432042-5117-4215-a78b-a5963bc9cde3
  modified: 2026-11-14T06:52:09.108Z
---

Karar (decide) ya da render kuralı değişince "klipte çalıştı" yetmez:
1. Değişikliği eldeki TÜM analizlerde (out/mha/e0302, out/kny/s3e04_clip, out/haikyu/s4e09, out/cg/...) çalıştır; eski decision_<lv>.json ile karşılaştırıp eklenen/düşen izleri listele.
2. Eklenen izlerden ~9 tanesini maskesi boyanmış ızgara olarak görüntüle (yanlış alarm + kimlik yayılması patlaması).
3. Render'ı üretilen videodan SIRALI kare okuyarak doğrula (seek yanlış kare verebilir); kullanıcının işaret ettiği kareleri ve sahne başı karelerini kontrol et.

**Why:** 2026-11-14: kafasız beden istisnası KNY'de doğruydu ama MHA'da Kaminari'yi 'kız' yapıp ~70 ize yaydı (yalnız 1. adımla yakalandı). Zaman yumuşatması 100. karede (sahne başı, komşuları parçalı) kadını AÇTI (yalnız 3. adımla yakalandı). Flicker ve 07:13 kaçağını kullanıcı videoyu izleyerek buldu.
**How to apply:** Her kural değişikliğinden sonra bu üç adım, kullanıcıya "düzeldi" demeden önce. İlgili: [[kolaysansur-project]], [[process-kill-and-gpu-jobs]]

**Ek (2026-11-15):**
- Izgarada karakteri maskeyle BOYAMA, yalnız kontur çiz: kırmızı dolgu siyah saçlı Shimizu'yu "kırmızı saçlı Saeko" gösterdi, kullanıcıya yanlış kişi adı verildi, fotoğraf isteyince ortaya çıktı.
- Yeni yöntem (yayma vb.) varsayılan yapılmadan önce bir TAM bölümde koşulmalı: 34 sn klipte görünmeyen bellek patlaması (işaretli kare başına 0.5 MB, ~5000 kare) ve kimlik yayma zinciri (bir anlık havlu/banyo/siluet → bölüm boyu karartma) yalnız tam bölümde çıktı.

- Render çıktısında zaman kayar: atlanan sahneler kesilir, kullanıcının söylediği süre çıktı videosunun süresidir. Kaynak kareye çevirmek için censors_<lv>.json'daki skip aralıklarını birleştirip öncekileri ekle (Haikyuu 18:34 kaynak = 16:58 çıktı; ilk bakışta yanlış sahneyi inceledim).
- Render kuralı değişince iki çıktı videosunu tüm bölüm boyunca karşılaştır: 160x90 gri karede "yeni siyah / kaybolan siyah" oranı > %3 olan saniyeleri listele (scratchpad vcmp.py yöntemi), sonra yalnız o saniyelere bak. Titreme ölçümü için de karartılan alanın kareden kareye değişimini ölç; kullanıcının "titriyor" dediği yeri gözle ızgarada aramak yanlış kare çiftine bakmama yol açtı.
- GPU render arka planda çalışırken segmentasyon testi GPU'da koşturulmamalı ([[process-kill-and-gpu-jobs]]); 2026-11-15'te bir kez çiğnendi.

2026-11-16: Ekrandaki aşırı/eksik karartmaların çoğunu kullanıcı izleyerek buldu (otobüs, orman, Haikyuu 16:55). Kural/render değişikliğinden sonra sayısal taramalar da çalıştır: (1) işaretsiz kafa kutusunun işaretli maskeden açtığı alan (scratchpad headleak.py mantığı), (2) yalnız `ayni_karakter` ile işaretli ve karede alanı >%15 olan izler, (3) çekim içinde işaretli grubun kare kare kapsama oranı salınımı. Test sahneleri `tools/odak_sahneler.json`'da; `python tools/odak.py -l orta --tmp out/odak_parca -o out/odak_orta_vN.mp4` tam bölüm analizinden yalnız o sahneleri render eder.

2026-11-24: Kullanıcı odak videosunda atlanan yerlerin neresi olduğunu anlayamadı (sessiz kesim). odak.py artık atlamanın öncesi/sonrasından --ctx (3 sn) gösterir, kesim yerine "ATLANDI saat-aralığı (sn) sebep" kartı koyar; --reuse ile atlamasız sahneler eski tmp'den alınır. İnceleme videosunda her karar (atlama dahil) görünür olmalı, sessiz kalmamalı.

**Ek (1 Ara 2026, BB S01E01):** Tam bölüm teslimi öncesi iki araç zorunlu (tools/bolum_izle.py sonunda otomatik):
- `tools/acilan_denetim.py WORK ESKI.json YENI.json CIKTI.mp4 TABLO.jpg` — kural gevşeyince açılan HER saniyenin çıktı karesi.
- `tools/erkek_bant_denetim.py WORK TABLO.jpg` — görünür bölümde bantsız iç çamaşırlı/çıplak gövdeli erkek adayları.
30 sn'lik ızgara örneklemesi ~20 sn'lik erkek avret açığını (karavan çekimi) kaçırdı; v1 "hazır" denmişti.
Yeni bir avret kuralı eklerken etkisini "yeni açık iz" kare tablosuyla da gör: ilk etek denemesi giyinik parti
kalabalığının beline bant düşürüyordu, ancak tabloda göründü. Bkz. [[erkek-ic-camasiri-ayirt]], [[erkek-bant-son-care]].

**Ek (2 Ara 2026):** decision_<lv>.json render sırasında yazılır ve `_absorb_fragments` parça izlerini (`parca:F`, fragment: true)
içerir; `decide()` çıktısında bunlar yoktur. Kural etkisini ölçerken eski karar dosyasıyla değil, aynı kodda decide↔decide
(kural kapalı/açık) karşılaştır. BB'de dosya↔decide farkı 7 "düşen kadın izi" gösterdi (hepsi parça, regresyon değildi)
ve 671/672/703'ü "yeni yakalanan" sanıp nota yanlış "açık kalıyordu" yazdım.

Altın maske regresyonu (tests/altin, 2 Ara): altın o günkü çıktının kopyası, fazla bantları da içerir. Bant kaldıran bir kural
"GERİ AÇILDI" verirse önce kaybolan pikselleri kare üstüne çiz (kırmızı kayıp / yeşil korunan): IC_GOR iz düzeyinde iki alarm da
askıdaki kot ve Jesse'nin yeleğiydi, gerçek iç çamaşırları korunuyordu. Görsel doğrulamadan sonra `bant_regresyon.py kaydet`.
