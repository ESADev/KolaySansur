---
name: process-kill-and-gpu-jobs
description: "Arka plan işlerini öldürme/duraklatma ve GPU işleri — pkill -f/pgrep -f kendi kabuğunu öldürür, SIGSTOP işi öldürür, tek GPU işi"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 57432042-5117-4215-a78b-a5963bc9cde3
  modified: 2026-11-14T06:45:22.581Z
---

- `pkill -f "<desen>"` ya da `pgrep -f "<desen>" | xargs kill` ASLA aynı komut satırında desenle birlikte çalıştırılmaz: Bash aracının kabuğu da o deseni içerdiği için kendini öldürür (exit 144). Bu 2026-11-13 ve 2026-11-14'te iki kez oldu, ikincisinde render başlatılamadı. Doğrusu: önce `ps -eo pid,args | grep "[d]esen"` ile PID'leri al, sonra ayrı komutta `kill <PID>`; harness işleri için TaskStop.
- Harness arka plan işine `kill -STOP` yapma: iş ölür (MHA analizi %55'te kayboldu).
- GPU işleri tek tek: iki analiz aynı anda birbirini ciddi yavaşlatır / OOM. `ONNX_MODE=cpu` tüm modellerde geçerli değil.

**Why:** Her biri saatlik işi ya da turu boşa harcattı; kullanıcı bekledi.
**How to apply:** Süreç öldürmeden önce bu notu hatırla. İlgili: [[kolaysansur-project]]

2026-11-16: Uzun işler `systemd-run --user --scope -p MemoryMax=6G -p MemorySwapMax=1G --unit=<ad> -- <komut>` ile başlatılmalı. Bellek taşarsa systemd-oomd yalnız o işi öldürür; yoksa Claude oturumunun da içinde olduğu tmux kapsamını öldürüyor (odak render 9 GB + 21 GB swap'a çıktı, oturum iki kez kapandı). Ayrı kapsam, oturum kapansa da işin sürmesini de sağlar (setsid nohup yetmedi).

2026-11-17 gece kuyruğu dersleri:
- Çalışan bash betiğini değiştirmek gerekti (sondaki `systemctl poweroff` ve Food Wars adımı iptal). Bash betiği satır satır okur; `sed -i` yeni inode yazar, çalışan bash eskisini okumaya devam eder. İşe yarayan: aynı uzunlukta bayt dizisini `open(p,'r+b')` ile yerinde yazmak. Kırılgan: bundan sonra kuyruk betiklerine baştan bir kontrol dosyası koy (her adımdan ve kapatmadan önce `out/logs/kuyruk.dur` / `kapatma.iptal` var mı bak), kullanıcı fikir değiştirince dosya oluşturmak yeter.
- Kuyruk sonunda bilgisayarı kapatma, kullanıcı sabah bilgisayardaysa onu keser; kapatmayı kullanıcı yokken anlamlı olacak kısa bir zaman penceresine bağla ya da sabah sor.
- Aynı systemd-run'ı iki kez başlatma: `--property=...` betikten SONRA yazılırsa betiğe argüman olur ve ünite yine başlar; ikinci deneme ikinci kopyayı çalıştırdı. Başlatmadan önce `systemctl --user is-active <ad>` kontrol et.

2026-11-27 gece: bilgisayar uzun süre dondu (kullanıcı: "gpu'yu veya ram'i bu kadar doldurma, çöker"). Sebepler:
- Makine 15 GB RAM. `MemoryMax=16G` sınır değil; 7G kullan.
- Harness arka plan görevi kesilince (kullanıcı araç çağrısını reddetti) içindeki `systemd-run --scope` işi ÖLMEDİ,
  yalnız kaydı durdu gibi göründü. Bunu "ölmüş" sanıp yeniden başlattım: aynı anda 3 render + 2 ffmpeg, 14.6 GB +
  15 GB swap.
- Render başlatmadan ÖNCE `ps -eo pid,rss,args | grep "[o]dak.py\|[g]ercek_\|[f]fmpeg -y"` ile çalışan iş var mı
  bak. Uzun işleri `systemd-run --user --unit=<ad>` (scope değil, servis) ile başlat, bitişi
  `systemctl --user is-active` ile izle.

2026-11-27 akşam — AYNI HATA İKİNCİ KEZ (kullanıcı bilgisayarı kapatmak zorunda kaldı: "hiçbir şey yapılmıyordu,
gpu mu ram mi dolmuştu, abartmışsın"). Her iş ayrı ayrı MemoryMax'lıydı ama TOPLAMI makineyi aştı: korpus GPU
analizi (7G) + CPU VLM llama-server (~3.5G) + VideoMAE (5G) + A/B (3G) + 3 rqbit indirici (4G+3G+3G) → RAM 13/14.
Kural: MemoryMax'lerin TOPLAMI ≤ ~9 GB (masaüstü + oturum payı). Aynı anda en çok: 1 ağır iş (GPU analizi YA DA VLM
YA DA A/B) + 1 indirici. Yeni iş açmadan önce `free -g` ve `systemctl --user list-units --state=active 'korpus*'
'vlm*' 'ab-*'`; available < 4 GB ise başlatma, sıraya (zincir ünitesine) ekle. Bellek baskısı uyarısı ("killed
because system is running low on memory") gelirse bu bir hata bildirimidir: hemen bir işi durdur, yeni iş açma.
KÖK NEDEN (aynı akşam bulundu): llama-server'ın istem önbelleği `--cache-ram` varsayılanı 8192 MiB; her yeni
görüntü istemi önbelleğe eklendi, VLM sunucusu 3 GB → 7.1 GB şişti. gercek/vlm.py artık `--cache-ram 0` verir
(sabit ~3 GB). Yeni bir yerel model sunucusu açınca RSS'ini birkaç dakika sonra tekrar ölç: model boyutu ≠ süreç belleği.

**Kitty çökmesi / CUDA "busy or unavailable" (2026-11-28):** asıl kök NVIDIA sürücü durumu bozulmasıydı —
`journalctl -k | grep NVRM` → "GspRmAlloc failed ... KernelChannelGroupApi alloc" (27 Kasım 21:26'dan beri). VRAM
tavanı/watchdog bunu çözmez; yalnız yeniden başlatma çözdü. Masaüstü uygulaması çökerse ya da GPU boşken CUDA
reddederse İLK iş kernel logu; ilk NVRM satırının zamanı = bozulmanın başlangıcı. Yeniden başlatma kullanıcıya önerilir
(Claude oturumu da kapanır, `claude --continue`).
