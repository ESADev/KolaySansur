---
name: inceleme-telefon
description: "Kullanıcı inceleme sayfasını telefondan (Termux SSH + Firefox, Tailscale) açıyor; Range, faststart, ters DNS ve reboot tuzakları"
metadata:
  node_type: memory
  type: project
  originSessionId: 57432042-5117-4215-a78b-a5963bc9cde3
  modified: 2026-11-29T21:35:12.928Z
---

Kullanıcı dışarıdayken klipleri telefondan izliyor: Termux ile SSH, sayfa Firefox'ta http://100.98.192.89:8765
(tools/gercek_inceleme.py 8765 100.98.192.89; LocalSend'e Tailscale üzerinden ulaşılamadı). 2026-11-29'da üç ayrı
sebeple "açılmıyor" oldu:

1. Mobil Firefox video için 206 Range ister; SimpleHTTP tam dosya yolluyordu → `_klip()` Range desteği.
2. moov atomu sondaydı → her yeni render'dan sonra `ffmpeg -c copy -movflags +faststart` (gercek_karartma_set render bunu yapmıyor).
3. Reboot sonrası: ks-inceleme systemd-run ile geçici (transient) birimdi, reboot'ta yok oldu; yeniden açınca
   HTTPServer.server_bind'in getfqdn() ters DNS sorgusu Tailscale adresinde sonsuza dek takıldı (süreç "active",
   port dinlemiyor). server_bind override ile çözüldü.

Kullanıcı bilgisayarı 29-30 Kasım'da iki kez kapattı: systemd-run birimleri (render, A/B ölçüm, sayfa) ve scratchpad
tamamen silindi, iki render baştan başladı. Uzun işlerin çıktısını out/ altına yaz, açılışta ilk iş sayfayı başlat.

KALICI ÇÖZÜM (2 Ara 2026, 3. kez reboot sonrası kapalı bulundu): ~/.config/systemd/user/ks-inceleme.service (enable, Restart=always —
Tailscale adresi açılışta henüz yoksa bind hatası yeniden denenir). systemd-run ile sayfa AÇMA.

Ayrıca: Bash sandbox'ı içinden curl yerel servise "refused" alabilir; servis testinde sandbox dışı dene.

**Why:** Kullanıcı geri bildirimi telefondan veriyor; sayfa açılmazsa saatlerce geri bildirim gelmiyor (bugün ~9 sa
hiç video isteği gelmedi, fark etmek geç oldu).
**How to apply:** Klip render'ından sonra faststart uygula; kullanıcı "geldim" deyince önce sayfayı sandbox dışından
curl ile doğrula (/set ve Range 206); 30+ dk sayfa isteği yoksa kullanıcıya sor. Bkz. [[kalici-servisler]], [[windscribe-tailscale]].
