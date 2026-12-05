---
name: kalici-servisler
description: KolaySansur korpus işleri 2026-11-27'den beri kalıcı systemd user servisleri (ks-*), linger açık — geçici systemd-run ile ikinci kopya açma
metadata:
  type: project
---
2026-11-27 21:10'da kullanıcı 2 günlüğüne gitti, kapanma/yeniden açılma önlemi istedi. Kurulan: ks-gpu.service, ks-inceleme.service (sayfa, 2 Ara),
ks-indir.service, ks-uyanik.service (uyku engeli), ks-vpn.timer; `loginctl enable-linger` açık. Ayrıntı ve
kapatma komutları research/gercek/GECE_PLANI.md "2 günlük kalıcı kurulum".

**Why:** Akşam aşırı yükle makine kilitlendi ve kullanıcı kapattı; işler geçici ünitelerdi, yeniden açılınca durdu.
**How to apply:** Korpus işçisi/indiriciyi artık `systemctl --user restart ks-gpu` ile yönet; `systemd-run
--unit=korpus-gpu` ile ikinci kopya açma (tek GPU işi). Kullanıcı dönünce uyku engelini (ks-uyanik) ve linger'ı
kapatmayı öner. Bellek kuralı: [[process-kill-and-gpu-jobs]].

Tuzak (2026-11-30): `systemd-run ... bash -c "...${f%.json}..."` — systemd komut satırındaki `${...}`'ı kendi
ortam değişkeni sanıp boşa açıyor ("Invalid environment variable name"); 122 dosya proje kökünde tek `_gap90.json`'a
kopyalandı. Kabuk parametre açılımı gereken döngüyü ayrı betik dosyasına yaz ya da `$$` ile kaçır.
