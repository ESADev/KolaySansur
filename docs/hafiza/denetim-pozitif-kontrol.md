---
name: denetim-pozitif-kontrol
description: Yeni yazılan denetim/fark aracının "0 aday / fark yok" sonucuna, bilinen bir hatayı yakaladığı gösterilmeden güvenme
metadata:
  type: feedback
---
Yeni bir denetim ya da karşılaştırma aracı "0" dediğinde bu, araç doğrulanana kadar bilgi değildir. Önce pozitif kontrol:
bilinen bir kaçağı geri getiren ayarla (ör. yeni kuralı kapat: KS_AVRET_CEKIM=0) koş, o kaçağı bulduğunu gör. Sonra
varsayılanla koş. Pozitif kontrol de 0 veriyorsa araç kördür.

**Why:** 1 Ara 2026'da iki kez yaşandı:
- `tools/bant_fark.py` 30 set klibinde "fark 0" dedi. Bilinen değişiklikle (ALT=0) de 0 → iki hata: modül reload iki
  Serit'i aynı ayara çekiyordu; set kliplerinin avret önbelleği eski anahtarla, oku() boş dönüyordu.
- `tools/erkek_bant_denetim.py` BB'de "aday 0" dedi, v4 "temiz" sanıldı; çıktıyı elle yoğun tarayınca 41:24-41:35 kaçağı
  çıktı. Araç yalnız bantsız izi arıyordu, "bant var ama kayık/eksik" sınıfına kördü. Kör nokta kapatılınca (bel-diz
  örtüm) v5'te de kaçak buldu (41:27 iz 2767) → son çare kuralı.
**How to apply:** Avret kuralı değişince önce `tools/bant_regresyon.py` (düzeltilmiş kaçakların altın maskesi). Render koduna (video.py) dokununca ayrıca `tools/render_regresyon.sh` (--only render + çıktı−kaynak farkı): Serit düzeyi test render adımlarını görmüyor (1-2 Ara: kimlik bölmesi, dev sahte kafa kutusu yalnız çıktıda yakalandı). Tam render sonrası `render_fark_denetim.py` + `KS_DENETIM_RESIM` ile çekim başına en kötü kareye bak. Denetim aracı yazınca/genişletince: pozitif kontrol → varsayılan → çıkan adayların kare tablosuna bak.
Tarama aracının ÇEKİM SEÇİMİ de bir kapsamdır: yeni bir sinyal (ör. VLM ic_gor) karara girince ic_sahne_tarama kapsamına da girmeli. 2 Ara: 80 sayfalık BB taraması "temiz" dedi, ama 729 (gömlek+külot, göbek altı açık) ic=0.0 olduğu için taramaya hiç girmemişti; ic_gor kapsamı eklenince bulundu.
Aracın sınıfını belgeye yaz ("şunu arar, şunu aramaz"). Teslimden önce araç + çıktıdan iç çamaşırı/riskli sahnelerin
saniyede 4 kare taraması birlikte. Bkz. [[rule-change-verification]], [[uzun-render-dondur]], [[erkek-bant-son-care]].

3 Ara: iki yeni VLM kuralının (KS_ERKEK_YUZ, KS_YUZ_ZAYIF) hedef vakaları A/B'den önce VLM cevabıyla kontrol edildi →
ikisi de başarısız. Biri kendi teşhis hatamdı: karanlık arka kareden "gaz maskeli Jesse" dedim, kırpım kız çocuktu.
Kural yazmadan önce hedef izin VLM kırpımlarına (vlm._iz_kirp) bak; siluetten cinsiyet/yaş teşhisi koyma.
İkinci olay aynı gece: yatak sahnesindeki karanlık ten alanını "Skyler, kaçan" sandım, aydınlatılmış kaynak kare Walt'ın kendi kolunu gösterdi; buna dayanıp verdiğim fp16 RED'i geri aldım. Karanlık sahnede kaçan/fazla hükmü vermeden önce kaynak kareyi eq=brightness ile aç.
