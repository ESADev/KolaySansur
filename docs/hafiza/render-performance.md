---
name: render-performance
description: Odak/render yavaşlığında önce profille; Cutie önbelleği içerik adresli, tek oturum; karar saf Python 3-4 sn
metadata:
  type: project
---

Karar (`decide`) bir bölüm için 3-4 sn; render hazırlığı (parça birleştirme + kare planı) ~20 sn. Odak render'ın
yavaşlığı 2026-11-17'de sahne başına tekrarlanan işlerden geliyordu: bütün bölümün maske PNG'lerini okumak,
gömülü altyazı taraması, ve Cutie önbelleğinin tüm işaretli iz listesine bağlı olması (tek kural değişince
bölümün tüm takibi yeniden). Düzeltildi: work/prop_groups.pkl içerik adresli, odakta yalnız istenen çekimler,
hazırlık bölüm başına bir kez, Cutie süreç başına tek oturum (yoksa GPU belleği ~37 sahnede tükeniyor).

**Why:** Kullanıcı "saf kod mantığı aşırı kısa sürmeli, uzun süren model/GPU olmalı" dedi; tahminle "karar
yavaş" deyip yanılmıştım, profil gerçeği bir turda gösterdi.
**How to apply:** Süre şikâyetinde önce cProfile ile tek sahne ölç, sonra konuş. Cutie kalitesi kullanıcı için
önemli: önbellek yalnız birebir aynı girdide kullanılmalı. Bekleme komutu öldürülebilir; systemd biriminin
durumunu (is-active, journalctl) kendin kontrol et. Bkz. [[analysis-speed-fp16]], [[process-kill-and-gpu-jobs]].
