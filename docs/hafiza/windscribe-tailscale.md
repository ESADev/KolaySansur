---
name: windscribe-tailscale
description: Windscribe VPN bağlıyken Tailscale koordinasyonu kopuyor → kullanıcı SSH ile bağlanamıyor; VPN kapalı tutulur
metadata:
  node_type: memory
  type: project
  originSessionId: 57432042-5117-4215-a78b-a5963bc9cde3
  modified: 2026-11-29T03:47:14.111Z
---

Windscribe (WireGuard, utun420) bağlıyken tüm trafik tablo 51820'ye gidiyor (rule 5209), tailscaled'in kontrol long-poll'u
("PollNetMap ... context canceled", "map response long-poll timed out") VPN üzerinden ölüyor → makine tailnet'te offline,
kullanıcı telefondan SSH yapamıyor (2026-11-28/29, "dünden beri bağlanamıyorum"). `windscribe-cli disconnect` sonrası
tek denemede Online. Ayrıca servis ortamında (ekransız) `windscribe-cli` kapalı GUI'yi açmaya çalışıp Qt SIGABRT veriyor
(gece 216 çökme). 2026-11-29: ks-vpn.timer durduruldu+disable, VPN kapalı; korpus indirme bütçesi 46.1/50 GB.

**Why:** Kullanıcının uzaktan erişimi (Tailscale SSH) torrent gizliliğinden önemli; kullanıcı "bağlanabilmeliyim sana" dedi.
**How to apply:** Torrent gerekirse önce kullanıcıya sor; VPN açılacaksa tailscaled fwmark 0x80000 trafiğini VPN dışına
alan root ip rule gerekir (kullanıcı çalıştırmalı). VPN açtıktan sonra `tailscale status --json` Self.Online kontrol et.
Bağlı: [[kalici-servisler]]
