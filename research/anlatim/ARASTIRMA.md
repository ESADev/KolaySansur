# Atlanan sahne anlatımı: araştırma (2026-11-30)

Kapsam: atlanan aralık için kısa, edepli, hikâyeye hizmet eden özet (metin + ses). Kod okunarak ve birincil
dokümantasyonla doğrulandı. Paket kurulmadı, GPU işi çalıştırılmadı. Yerel sürümler (salt `--help`/`--version`):
Claude Code 2.1.332, codex-cli 0.172.0, opencode 2.4.2. Piper kurulu değil.

## 1. Özet öneri

**Mimari (tek paragraf).** Anlatım, `decide` ile `render` arasına giren ayrı ve isteğe bağlı bir aşamadır. Çekirdeği
bir **dosya kuyruğu**dur: `kolaysansur anlat hazirla WORK` atlanan sahneleri olaylara birleştirir (yakın atlamalar
tek olay), her olay için `WORK/anlatim/olay_NNN/` altına `istek.json` (süre, kategori, öncesi/sırası/sonrası
altyazı metni) ve yalnız **güvenli kareler** koyar: atlamadan hemen önceki ve hemen sonraki izlenen (zaten
karartılmış) çekimlerden kareler. Atlanan aralığın içinden kare varsayılan olarak gitmez. Harness'e ulaşmak için üç
taşıyıcı aynı kuyruğu kullanır: (1) **headless adaptör** (`claude -p`, `codex exec`, `opencode run`, ya da kullanıcı
tanımlı komut şablonu) olay başına bir çağrı yapar ve JSON şemasına uyan `cevap.json` yazdırır; (2) **MCP sunucusu**
(`kolaysansur mcp`) etkileşimli oturumdaki harness'e `bekleyen_olaylar / olay_getir / anlatim_yaz` araçlarını açar;
(3) **elle**: kullanıcı harness'ini klasörde açıp "kuyruğu işle" der, ajan dosyaları okuyup yazar. Uygulama hiçbir
LLM API'sine bağlanmaz; harness yoksa `cevap.json` oluşmaz, render yalnız atlar. `anlat seslendir` Piper ile
`anlatim.wav` üretir. `render` olay başında 3-8 sn'lik tipografik kart (son izlenen karenin bulanık hâli üstünde
metin) + Piper sesi ekler, altyazıları buna göre kaydırır ve ayrı bir "Anlatım" altyazı izi yazar.

```
 analyze ──► decide ──► decision_<seviye>.json (scenes: action=skip)
                              │
                              ▼
               anlat hazirla  ── olay birleştirme (boşluk ≤ 2 sn), süre eşiği (≥ 6 sn)
                              │   altyazı: gömülü akış > yan .srt/.ass > (yoksa) yerel ASR
                              │   kareler: atlamadan ÖNCEKİ ve SONRAKİ izlenen çekimden, karartılmış render
                              ▼
               WORK/anlatim/olay_NNN/{istek.json, once_*.jpg, sonra_*.jpg}  ◄── tek gerçek kaynak
                              │
        ┌─────────────────────┼──────────────────────────┐
        ▼                     ▼                          ▼
  headless adaptör       MCP sunucusu (stdio)       elle (harness klasörde)
  claude -p / codex exec  bekleyen_olaylar,          "kuyruğu işle" istemi,
  / opencode run / şablon olay_getir, anlatim_yaz    ajan dosyaları okur/yazar
        └─────────────────────┼──────────────────────────┘
                              ▼
               olay_NNN/cevap.json  {metin, baslik, guven, reddedildi?}  (şema doğrulamalı)
                              │
               anlat seslendir ── Piper (tr_TR-dfki-medium) → olay_NNN/anlatim.wav
                              ▼
               render ── olay başında kart kareleri + anlatım sesi ekler, softsub zamanlarını kaydırır,
                         "Anlatım" altyazı izi; cevap.json yoksa eski davranış (yalnız atla)
```

**Neden dosya kuyruğu çekirdek:** her harness dosya okuyup yazabilir; headless çağrı ve MCP yalnızca taşıyıcıdır.
Hata ayıklama (hangi olaya ne gitti, ne döndü) diskte görünür; harness değiştirmek kuyruğu bozmaz; işler yarıda
kalırsa kaldığı yerden sürer.

## 2. Harness bağlantısı

### 2.1 Karşılaştırma tablosu

| Harness | Headless komut | Görüntü girdisi | Yapılandırılmış çıktı | MCP istemcisi | Kaynak |
|---|---|---|---|---|---|
| Claude Code | `claude -p "<istem>"`; stdin de okunur (10 MB sınırı) | Bayrak yok. Read aracı PNG/JPEG/GIF/WebP dosyasını "görsel içerik" olarak okur → istemde dosya yolu verilir, `--allowedTools Read` ile izin. Alternatif: `--input-format stream-json` (Agent SDK mesajları) | `--output-format json --json-schema '<şema>'` → `structured_output` alanı; ret olursa alan yok | Evet: `--mcp-config`, `--strict-mcp-config`; MCP aracı görüntü döndürürse Claude satır içi görür | [headless](https://code.claude.com/docs/en/headless), [CLI ref](https://code.claude.com/docs/en/cli-reference), [tools (Read/images)](https://code.claude.com/docs/en/tools-reference), [MCP](https://code.claude.com/docs/en/mcp) |
| Codex CLI | `codex exec "<istem>"` ya da `codex exec -` (istem stdin'den) | **Evet:** `-i, --image <FILE>...` | `--output-schema <dosya>` + `-o/--output-last-message <dosya>`; `--json` JSONL olay akışı | Evet: `codex mcp add/list`, `~/.codex/config.toml` | [non-interactive](https://learn.chatgpt.com/docs/non-interactive-mode), yerel `codex exec --help` |
| opencode | `opencode run [mesaj]` | **Evet:** `-f, --file <dosya>` (mesaja dosya ekler) | `--format json` (olay akışı); şema zorlama bayrağı yok → biz doğrularız | Evet: `opencode.jsonc` → `mcp.servers.<ad>.type="local"`, `opencode mcp add` | [CLI](https://opencode.ai/docs/cli/), [MCP](https://opencode.ai/docs/mcp-servers/), yerel `opencode run --help` |
| Gemini CLI (not) | `gemini -p` | Bu sayfada belgelenmemiş (`@dosya` sözdizimi CLI ref'te olabilir, doğrulanmadı) | `--output-format json` | Var (README), bu araştırmada doğrulanmadı | [headless.md](https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/headless.md) |

Önemli bulgular:

- **Claude Code'da `--bare`**: hook/skill/CLAUDE.md/MCP keşfini atlar, hızlı başlar, ama **abonelik girişini
  kullanmaz, `ANTHROPIC_API_KEY` ister**. Kullanıcı aboneliğiyle çalışacaksa `--bare` kullanılmamalı; onun yerine
  `--strict-mcp-config --tools Read --no-session-persistence` ile yüzey daraltılır. `-p` modunda güvenilmemiş
  klasördeki `.claude/settings.json` hook'ları ve `.mcp.json` sunucuları **onaysız çalışır** → adaptör, çağrıyı
  boş bir iş klasöründe (`WORK/anlatim/olay_NNN/`) yapmalı, kullanıcının film klasöründe değil.
- **Codex `exec` varsayılan olarak salt-okur sandbox'tadır** (dokümanda açıkça yazıyor) ve git deposu dışında
  `--skip-git-repo-check` ister. Bizim kullanım için salt-okur yeterli: kareler `-i` ile gider, cevap `-o` ile
  dosyaya yazılır. Yerelde `codex` bir kabuk takma adıyla `--yolo` ekleniyor; adaptör `command codex` ile takma
  adı atlamalı.
- **MCP sampling (sunucunun istemciden LLM tamamlaması istemesi)** spesifikasyonda var ve görüntü içeriği taşıyabilir
  ([spec](https://modelcontextprotocol.io/specification/2025-06-18/client/sampling)), ama Claude Code MCP
  dokümanında sampling desteği **geçmiyor** (elicitation geçiyor). Yani "MCP sunucusu arka planda harness'in modelini
  çağırsın" yolu güvenilir değil. MCP yalnızca **çekme** modeli olarak çalışır: kullanıcı harness oturumunu açar,
  ajan araçları çağırır.
- Üç harness de stdio MCP sunucusu ekleyebiliyor; MCP araç sonucunda görüntü döndürülürse Claude Code satır içi
  görüyor (Codex/opencode için ayrı doğrulama gerekir).

### 2.2 Önerilen bağlantı

1. **Varsayılan: headless adaptör, komut şablonu.** `~/.config/kolaysansur/anlatim.toml` (ya da TUI ayarı):

   ```toml
   [harness]
   tur = "claude"          # claude | codex | opencode | ozel
   # ozel için: {istem_dosyasi} {kareler} {sema} {cikti} yer tutucuları
   komut = "mytool --prompt-file {istem_dosyasi} --out {cikti}"
   paralel = 2
   zaman_asimi_sn = 120
   ```

   Hazır şablonlar:
   - claude: `claude -p --output-format json --json-schema "$(cat sema.json)" --tools Read --allowedTools Read --strict-mcp-config --no-session-persistence --max-turns 3 < istem.txt` (istem kare yollarını içerir; çalışma dizini olay klasörü)
   - codex: `command codex exec --skip-git-repo-check --ephemeral -i once_1.jpg -i sonra_1.jpg --output-schema sema.json -o cevap.json - < istem.txt`
   - opencode: `opencode run --format json -f once_1.jpg -f sonra_1.jpg "$(cat istem.txt)"` → son metin bloğundan JSON ayıklanır, şemayla doğrulanır.

   Her durumda çıktı `jsonschema` ile doğrulanır; geçmezse bir kez yeniden denenir, sonra olay "anlatımsız" kalır.
2. **İsteğe bağlı: MCP sunucusu** (`kolaysansur mcp`, stdio). Toplu iş yerine oturum içinde çalışmak isteyen,
   ya da headless çağrısı kotaya takılan kullanıcı için. Araçlar: `bekleyen_olaylar()`, `olay_getir(id)` (metin +
   güvenli kareler ImageContent olarak), `anlatim_yaz(id, metin, baslik)`. Kurulum tek satır:
   `claude mcp add kolaysansur -- kolaysansur mcp WORK`, `codex mcp add ...`, `opencode mcp add ...`.
3. **Elle mod**: `istek.json` yanında `TALIMAT.md` (istem). Hiçbir entegrasyon gerektirmez; en kötü durum yedeği.

"Kolay bağlanma" ölçütü: kullanıcı yalnız `tur` seçer. `kolaysansur anlat dene` tek bir sahte (masum) olayla
uçtan uca çağrı yapıp harness'in kurulu, oturum açık ve şemaya uyduğunu söyler.

### 2.3 İstem ve şema (taslak)

Şema: `{"metin": str ≤ 220 karakter, "baslik": str ≤ 40, "guven": 0-1, "yeterli_bilgi": bool}`.
İstem ilkeleri: "Bir izleyici bu aralığı görmeyecek. Yalnız hikâye için gerekli olanı (kim, nerede, ilişki/olay
değişimi, sonraki sahneye bağlayan bilgi) 1-2 cümle, edepli Türkçe yaz. Fiziksel/cinsel ayrıntı, beden betimi,
çağrışım yapan sıfat yazma. Bilgi yetersizse `yeterli_bilgi=false`." Film adı, dosya adı, yol gönderilmez; olay
kimliği yalnız `olay_017` gibi.

## 3. Harness'e ne gönderilecek (güvenlik ve mahremiyet)

Kural: **ham müstehcen kare hiçbir koşulda gitmez.** Üç kademe:

| Kademe | İçerik | Varsayılan | Gerekçe |
|---|---|---|---|
| A. Yalnız metin | Aralıktaki altyazı satırları + önceki/sonraki ~30 sn altyazı + kategori ("öpüşme", "çıplaklık"…), süre | Evet | Hiç kare yok. Çoğu atlamada diyalog hikâyeyi taşır. |
| B. Bağlam kareleri | A + atlamadan **önceki** son izlenen çekimden 1-2 ve **sonraki** ilk izlenen çekimden 1-2 kare, **karartılmış render** (kişi siluetleri kararmış), 512 px'e küçültülmüş | Evet (A ile birlikte) | Bu kareleri izleyici zaten görüyor; "kim, nerede" bilgisini verir. |
| C. Aralık içi kare | Atlanan aralıktan kare, ama yalnız tüm kişi maskesi kararmış + ağır bulanık/düşük çözünürlük | **Hayır, açık rıza** | Atlama kararı "karartma yetmez" demektir; karartılmış hâli bile poz/çağrışım taşıyabilir. Bulut sağlayıcının içerik filtresine takılma ve hesap riski. |

Uygulama: karartılmış kare render yolundan alınmalı (ham `cv2.VideoCapture` karesi değil). `render_video`
`KS_ATLAMASIZ=1` ile atlanan sahneyi karartılmış yazabiliyor (`kolaysansur/video.py:2434`); `--only` odak render
ile yalnız bağlam kareleri hızlı üretilebilir. Ek koruma: gönderilecek her kare göndermeden önce mevcut NudeNet/JoyTag
ile yeniden puanlanır, eşik üstündeyse gönderilmez (kendi kendini denetleyen bekçi).

Ara seçenek (D, yerel): Qwen3-VL-2B zaten yerelde ham kareleri görüyor (`kolaysansur/gercek/vlm.py`). Yerel VLM'den
aralık için **olgusal, kısa** betim ("iki kişi bir yatak odasında konuşuyor, kadın ağlıyor") alınıp harness'e yalnız
metin olarak verilebilir. Hiçbir kare dışarı çıkmaz. Riski: 2B model betimi müstehcen ayrıntı içerebilir (harness
süzer) ya da yanlış olabilir; CPU'da kare başına saniyeler. Prototipte A+B ile karşılaştırılmalı.

Mahremiyet notu: altyazı metni filmi tanımlar; dosya adı gönderilmese de sağlayıcı filmi tanıyabilir. Bu, kullanıcının
kendi harness'i ve kendi sağlayıcısıdır; ilk kullanımda bir kez açık onay ("altyazı ve karartılmış kareler
yapay zekâ sağlayıcınıza gönderilecek") alınmalı.

## 4. Seslendirme: Piper Türkçe

**Durum değişti:** `rhasspy/piper` 6 Ekim 2025'te arşivlendi (MIT), geliştirme
[OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl)'e taşındı (**GPL-3.0**, `pip install piper-tts`,
espeak-ng gömülü). **fahrettin ve fettah sesleri 30 Aralık 2025'te katkıcıların isteğiyle depodan kaldırıldı**
([piper-voices commit b145f2a](https://huggingface.co/rhasspy/piper-voices/commits/main/tr)). Bugün depoda tek Türkçe
ses var: `tr_TR-dfki-medium`.

| Ses | Durum | Kalite | Lisans | Not |
|---|---|---|---|---|
| tr_TR-dfki-medium | Depoda | medium (22 kHz VITS) | **CC BY-NC-SA 4.0** ([MODEL_CARD](https://huggingface.co/rhasspy/piper-voices/raw/main/tr/tr_TR/dfki/medium/MODEL_CARD)) | Veri: MaryTTS dfki-ot; İngilizce lessac'tan ince ayar. Ticari olmayan kullanım; dağıtımda atıf + aynı lisans. Dinlenip ses tonu/telaffuz değerlendirilmeli |
| tr_TR-fahrettin-medium | **Kaldırıldı** | — | — | Katkıcı isteğiyle kaldırıldığı için kopyasını dağıtmak/varsayılan yapmak uygun değil |
| tr_TR-fettah-medium | **Kaldırıldı** | — | — | Aynı |

Çalıştırma: Python API ([API_PYTHON.md](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/API_PYTHON.md)):
`PiperVoice.load(".../tr_TR-dfki-medium.onnx")`, `voice.synthesize_wav(metin, wav_file, syn_config=SynthesisConfig(length_scale=…, noise_scale=…, volume=…))`;
GPU için `use_cuda=True` + `onnxruntime-gpu`. Anlatım cümleleri kısa olduğundan **CPU yeterli** (VITS medium; hız
prototipte ölçülecek, GPU başka işte). Model dosyası `.onnx` + `.onnx.json`.

Lisans dikkat: piper1-gpl GPL-3.0'dır. KolaySansur onu `import` ederse dağıtımda GPL yükümlülüğü doğar;
**ayrı süreç (CLI: `python -m piper`)** olarak çağırmak ayrımı korur. dfki sesi NC: proje ticari dağıtılacaksa ses
kullanıcıya "indir" adımıyla aldırılmalı, pakete gömülmemeli.

Yerel/açık alternatifler (kısaca):

| Model | Türkçe | Lisans | Kaynak | Not |
|---|---|---|---|---|
| Chatterbox Multilingual (Resemble AI) | Evet (23 dil) | MIT | [GitHub](https://github.com/resemble-ai/chatterbox) | 500M, ses klonlama; GPU ister, README depo arşivlendi diyor. Kalite muhtemelen Piper'dan iyi; 8 GB'ta GPU paylaşımı sorunu |
| XTTS-v2 (Coqui) | Evet | CPML (ticari değil) | [HF](https://huggingface.co/coqui/XTTS-v2) | Şirket kapandı; lisans kısıtlı |
| MMS-TTS tur (Meta) | Evet | CC-BY-NC 4.0 | [HF](https://huggingface.co/facebook/mms-tts-tur) | VITS 36M, transformers; düz/robotik |
| Kokoro-82M | **Hayır** | Apache-2.0 | [VOICES.md](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md) | Türkçe yok |
| espeak-ng | Evet | GPL-3.0 | — | Son çare, robotik |

Öneri: Piper dfki ile başla (CPU, hızlı, tek ses). Kalite yetmezse Chatterbox'ı yalnız GPU boşken toplu (anlatımlar
render'dan önce bir kez üretilir) dene.

## 5. Erotik ses algılama

Projede durum: `tools/gercek_ses.py` → `WORK/ses.npz`, **LAION CLAP `clap-htsat-unfused`** (Xenova ONNX, CPU,
4 sn pencere / 2 sn adım, 512 boyutlu birim gömme; `models/gercek/clap/`). Ölçülmüş sonuç
(`research/gercek/ciplaklik-gece.md`): GoT'ta "inleme" istemleri **AUC 0.50-0.62**, müzikli genelev sahneleri
ayrılmıyor; karara girmedi.

**Kilit tasarım gözlemi:** siyah ekran modunda ses algılayıcı bir **bekçi**dir: "erotik ses var" derse sahne eskisi
gibi atlanır. Yani yanlış pozitif ucuzdur (yalnız siyah ekran yerine atlama olur), yanlış negatif pahalıdır (inleme
izleyiciye gider). Eşik yüksek duyarlılığa (recall) ayarlanır; düşük kesinlik kabul edilebilir.

AudioSet ontolojisinde "moan/sex/kiss" sınıfı **yok**; en yakın 527 etiket (AST `id2label`'dan doğrulandı):
`25 Wail, moan` (tanım: "...pain, sadness, or pleasure"), `26 Sigh`, `38 Groan`, `39 Grunt`, `41 Breathing`,
`44 Gasp`, `45 Pant`, `24 Whimper`, `15 Whispering`, `467 Slap, smack`, `447 Squish`; bağlam için `0 Speech`,
`137 Music` ([ontology.json](https://github.com/audioset/ontology)). Bunlar kavga, korku, spor, ağlamada da yanar →
tek başına sınıflayıcı değil, bekçi olarak uygundur.

| Seçenek | Lisans | Yerel/ONNX | Artı | Eksi |
|---|---|---|---|---|
| CLAP sıfır-atış (mevcut) | Apache-2.0 | Var, kurulu | Ek iş yok; `ses.npz` hazır | Ölçülmüş AUC 0.50-0.62, zayıf |
| CED-base (mispeech) | Apache-2.0 | **`model.onnx` HF'te hazır** ([HF](https://huggingface.co/mispeech/ced-base)) | AudioSet 527 etiket, ONNX hazır, CPU | Doğruluk bu alanda ölçülmedi |
| PANNs Cnn14 | MIT | PyTorch; ONNX dışa aktarım bizde (`panns_inference`) ([GitHub](https://github.com/qiuqiangkong/audioset_tagging_cnn)) | Olgun, mAP 0.431, 16 kHz varyantı | ONNX hazır değil |
| AST (MIT/ast-finetuned-audioset) | BSD-3 | safetensors; ONNX dışa aktarım gerekir ([HF](https://huggingface.co/MIT/ast-finetuned-audioset-10-10-0.4593)) | Güçlü | Ağır (ViT, 10 sn pencere), CPU'da yavaş |
| BEATs (Microsoft) | MIT | PyTorch | Güçlü | Kontrol noktaları dağınık, ONNX yok |
| CLAP sondası (doğrusal) | — | Mevcut gömmelerle | Eğitim için etiketli korpus elde (VideoSkip referansı, karar videoları) | Az pozitif örnek; aşırı uyum riski (red-team uyarısı) |

Öneri: bekçi = **CED-base ONNX'in "vokal olmayan nefes/inleme" grubu (25,26,38,39,41,44,45,24) toplam olasılığının
aralıktaki maksimumu** VE **CLAP sıfır-atış skoru**ndan biri eşiği aşarsa siyah ekran reddedilir. Eşik, korpustaki
atlanan sahnelerde "inleme var" diye elle etiketlenmiş küçük bir setle recall ≥ 0.95'e ayarlanır. Ayrıca müzik
olasılığı yüksek aralıklarda (ses altında inleme gizlenebilir) siyah ekran kapalı.

## 6. Fikirlerin değerlendirmesi

### a) Siyah ekran modu (görüntü siyah, diyalog + altyazı sürer)

- **Yapılabilirlik: yüksek, ucuz.** `render_video` atlanan kareleri boruya hiç yazmıyor ve sesi `aselect` ile
  kesiyor. Siyah ekran için: o aralıkta siyah kare yazılır, ses kesilmez, softsub kaydırması o aralığı atlama
  listesine koymaz. Karardaki sahneye `action: "siyah"` eklenir.
- **Ne zaman uygun:** (1) aralıkta konuşma oranı yüksek (Silero VAD / CED `Speech`), (2) ses bekçisi temiz,
  (3) diyalog sözlü içerik filtresinden geçti (aşağıda d). Örnek: Cool Hand Luke koğuşu.
- **Risk:** konuşma erotikse siyah ekran ses yoluyla aynı içeriği verir → (d) zorunlu ön koşul. Uzun siyah ekran
  izleyiciyi sıkar → üst sınır (ör. 60 sn), aşarsa atla + anlatım.
- **Öneri:** evet, ikinci adımda. Anlatımla birleşir: siyah ekranın köşesine küçük "sahne gizlendi" etiketi.

### b) Erotik ses algılama: bölüm 5.

### c) İllüstrasyon

- **8 GB'ta mümkün mü:** teknik olarak evet. FLUX.1-schnell (Apache-2.0) GGUF nicemlenmiş sürümleri
  ([city96/FLUX.1-schnell-gguf](https://huggingface.co/city96/FLUX.1-schnell-gguf)), Z-Image-Turbo (Apache-2.0), SDXL
  (OpenRAIL++) 8 GB'ta CPU offload/nicemlemeyle çalışır. Görsel başına onlarca saniye, GPU analizle yarışır.
- **Sorunlar:** (1) karakterler oyunculara benzemez, izleyiciyi şaşırtır; (2) romantik sahne istemi görüntü
  modellerinde çağrışımlı sonuç üretebilir, yani ürettiğimiz şeyi yine denetlemek gerekir; (3) çizim, edepli metnin
  verdiği bilgiye bir şey eklemez; (4) harness'ler görüntü üretmez (Claude Code'da yok), yerel üretim şart.
- **Öneri: hayır (şimdilik). Tipografik kart.** Arka plan: atlamadan önceki son izlenen karenin ağır bulanık, koyulaştırılmış
  hâli (bağlamı bedavaya verir, yeni içerik üretmez). Üstünde başlık (ör. "Ertesi sabah"), 1-2 satır anlatım, küçük
  "anlatım" ikonu. Türkçe karakterli font (sistemde Noto Serif var). Kart karelerini Python/PIL ile çizip render
  borusuna yazmak yeterli; ffmpeg `drawtext` gerekmez.

### d) Sözlü içerik (altyazı incelemesi)

Kullanıcı kararı: saf erotik konuşma atlanır; hikâyeye katkılı ama "çok hayal ettiren" konuşma da atlanır, yerine
kısa anlatım. Görsel modeller bunu göremez (Blast from the Past: 4 olay, 97 sn, sokakta/lokantada giyinik diyalog).

**Altyazı kaynağı, öncelik sırasıyla:**
1. Gömülü metin akışı (`softsub.sources`: ass/ssa/subrip/mov_text/webvtt zaten algılanıyor).
2. Yandaki `.srt/.ass` (aynı fonksiyon).
3. Resim altyazı (PGS/DVD): `softsub` tanıyor ama OCR yok → ASR'ye düş (ya da ileride OCR).
4. **Yerel ASR: faster-whisper** (MIT, [README](https://github.com/SYSTRAN/faster-whisper)). README ölçümü (RTX 3070 Ti 8 GB,
   large-v2, 13 dk ses): fp16 1:03 / 4.5 GB, int8 0:59 / 2.9 GB, int8 batch=8 0:16 / 4.5 GB. `large-v3-turbo` daha
   hızlı; Türkçe ve İngilizce destekli. `vad_filter=True` (Silero) sessizlik/müzikte uydurmayı azaltır,
   `word_timestamps=True` kelime zamanı verir. 2 saatlik film int8 batched ile kabaca birkaç dakika (GPU boşken;
   ölçülecek). CPU int8 de çalışır ama çok daha yavaş. Alternatif: whisper.cpp (MIT, CUDA'lı).
5. İnternetten altyazı indirme (OpenSubtitles vb.): **yalnız not.** Film adını/hash'ini dış servise göndermek
   mahremiyet meselesi; varsayılan kapalı, ayrı açık rıza.

**Akış:**
1. Tüm altyazı **yalnız metin** olarak, ~5 dk'lık örtüşen pencerelerle harness'e gider (film adı yok). Bir film
   ~1500 satır, toplam birkaç on bin token: makul.
2. Harness her şüpheli aralık için döndürür: `{bas, son, sinif: saf_erotik | hayal_ettiren | ima_hafif | temiz,
   hikaye_katkisi: 0-1, gorsel_gerekli: bool, anlatim: str}`.
3. `gorsel_gerekli` olanlar için bölüm 3'teki A/B kademesiyle ikinci tur (bağlam kareleri).
4. Kural: `saf_erotik` → atla; `hayal_ettiren` → atla + anlatım; `ima_hafif` → seviyeye göre (kati seviyede atla);
   `temiz` → dokunma. Sonuç `decision`'a `categories: ["sozlu"]` sahneleri olarak birleşir (yeni kategori,
   mevcut birleştirme kurallarına girmemeli: ayrı ölçülmeli).
5. Zamanlama hassasiyeti: altyazı satırı sınırları ±0.5 sn; atlama satırın tamamını kapsamalı (yarım cümle kalmasın),
   ASR kelime zamanlarıyla iyileştirilebilir.

**Riskler:** LLM tutarlılığı (aynı film iki koşuda farklı karar) → `temperature` kontrolü harness'te yok; çözüm:
gerekçe alanı + kullanıcı inceleme sayfasında onay. Fazla atlama: "hayal ettiren" öznel; seviye başına eşik ve
inceleme kartı gerekir. Ölçüm: VideoSkip referansında sözlü olaylar ayrı sütun.

## 7. Zamanlama ve oynatıcı tarafı

Koddan: `render_video` (`kolaysansur/video.py:2404`) **yeni video üretiyor**: kareler `rawvideo` borusuyla
libx264'e yazılır, atlanan kareler yazılmaz; ses `aselect='not(between(t,a,b)+...)'` ile kesilir;
`softsub.mux(src, out, skip_spans)` altyazı zamanlarını `_Retime` ile kaydırır. Ayrıca `censors_<seviye>.json`
GuvenliIzle oynatıcısı için orijinal zaman çizelgesinde kayıt üretir.

Ölçülen veri (64 karar dosyası, 929 atlama): atlama süresi **medyan 3.0 sn**, p10 0.6, p90 14.1, maks 145 sn.
Yani atlamaların çoğu kısa ve parçalı; anlatım **olay** düzeyinde olmalı: aralarında ≤ 2 sn olan atlamalar tek olay,
toplam ≥ 6 sn olan olaya anlatım (daha kısasına yalnız atlama; 1 sn'lik kesime 5 sn kart koymak izlemeyi bozar).

**Öneri: atlama noktasında kısa kart (atlanan süreyi doldurmaya çalışmadan).**
- Kart süresi = anlatım sesi süresi + 0.6 sn, en az 2.5, en çok 8 sn. Atlanan süre karttan kısaysa bile kart
  uzunluğu anlatıma göredir (kısa olaylara zaten anlatım yok).
- Neden süreyi doldurmuyoruz: 60 sn'lik atlamaya 60 sn kart izlemeyi öldürür; anlatımın işi bilgi vermek.
- Render değişikliği:
  - Video: olay başlangıç karesinde K = süre×fps kart karesi boruya yazılır.
  - Ses: `aselect` yerine bölüm listesiyle `atrim` parçaları + anlatım wav'ları (süreye göre sessizlikle
    doldurulmuş, `apad`) `concat` filtresiyle birleşir. Çoklu ses akışında (dublaj + orijinal) anlatım her akışa
    eklenir.
  - Altyazı: `_Retime` yalnız çıkarma biliyor; "ekleme" (kaynak t'de +K sn) desteği gerekir. Kart metni ayrı bir
    "Anlatım (tur)" softsub izine yazılır; işitme engelli izleyici için de yararlı.
  - `--anlatim auto|on|off`; `cevap.json` yoksa eski yol birebir korunur (regresyon yok).
- GuvenliIzle (oynatıcı tarafı) için: `censors_*.json` kaydına `narration: {text, audio}` alanı eklenebilir; oynatıcı
  desteği ayrı iş, not edildi.

## 8. Prototip planı (sırayla, her adım kanıtla doğrulanır)

1. **Olay çıkarımı + kuyruk** (`anlat hazirla`): korpustaki 5 klipte olay listesi ve klasörler. *Kanıt:* olay
   sayısı/süre dağılımı tablosu; her olay klasöründeki karelerin **atlanan aralığın dışından** geldiğinin otomatik
   testi (kare zamanı ∉ skip aralıkları) ve NudeNet yeniden puanının eşik altı olduğu.
2. **Harness adaptörleri** (claude/codex/opencode + `anlat dene`): masum sahte olayla üç harness'te uçtan uca.
   *Kanıt:* her biri için şema doğrulamasından geçen `cevap.json`, çağrı süresi, çalışma dizini dışına yazma yok.
3. **Anlatım kalitesi**: 10 gerçek olay, A (yalnız metin) vs A+B (bağlam kareli) vs D (yerel VLM betimi).
   *Kanıt:* kör değerlendirme sayfası (kullanıcı/jüri ajanı): doğruluk, edep, hikâyeye katkı 1-5; ret/boş cevap oranı.
4. **Piper seslendirme**: dfki-medium ile 10 anlatım. *Kanıt:* wav'lar + CPU gerçek-zaman katsayısı ölçümü +
   kullanıcının dinleme notu (telaffuz hataları listesi).
5. **Render entegrasyonu**: kart + ses + altyazı kaydırma, `--only` odak render ile 3 olay. *Kanıt:* çıktı süresi =
   kaynak − atlanan + kart süreleri (±1 kare); `ffprobe` ile ses/video süre eşitliği; altyazı satırlarının kart
   sonrası doğru zamanda çıktığını gösteren 3 ekran görüntüsü; `cevap.json` silinince çıktının eski render ile
   aynı olduğu (md5/kare sayısı).
6. **Siyah ekran + ses bekçisi + sözlü içerik** (ayrı dal): CED-base ONNX bekçisinin elle etiketli setteki
   recall/yanlış pozitifi; Blast from the Past sözlü olaylarında harness etiketlerinin VideoSkip referansıyla
   örtüşmesi. *Kanıt:* tablo (kaçan/fazla sn, mevcut A/B ölçütüyle).

## 9. Riskler

| Risk | Etki | Azaltma |
|---|---|---|
| Sağlayıcı reddi / içerik bayrağı | Anlatım yok, hesap uyarısı | Kare yalnız bağlam (izlenen) kareleri; aralık içi kare opt-in; istem "hikâye özeti" çerçevesinde; ret → sessizce anlatımsız |
| Anlatımın kendisi müstehcen ya da çağrışımlı | Ürünün amacını bozar | Şemada uzunluk sınırı; yerel yasaklı kelime süzgeci; çıktıyı yerel Qwen'e "uygunsuz mu" diye sordurmak; inceleme sayfası |
| Spoiler/yanlış bilgi | İzleyiciyi yanıltır | Yalnız aralık ±30 sn bağlam verilir, sonraki olaylar verilmez; `yeterli_bilgi=false` → anlatım yok |
| Mahremiyet (altyazı/film tanınır) | Kullanıcı verisi sağlayıcıda | Tek seferlik açık rıza; film adı/yol gönderilmez; varsayılan kapalı özellik |
| Claude `-p` güvenilmemiş klasörde hook/MCP çalıştırır | Beklenmeyen kod | Çağrı olay klasöründe, `--strict-mcp-config --tools Read` |
| `--bare` abonelikle çalışmaz | Kullanıcı şaşırır | Varsayılan şablonda `--bare` yok |
| Kota/süre (olay başı çağrı) | Uzun film saatler | Paralellik 2, olay birleştirme, ≥ 6 sn eşiği; MCP/elle modu ile tek oturumda toplu işleme |
| Piper Türkçe tek ses, NC lisans; piper1-gpl GPL | Kalite/dağıtım | Ayrı süreç çağrısı; sesi kullanıcıya indirt; Chatterbox alternatifi |
| Ses bekçisi inlemeyi kaçırır (siyah ekran) | İzleyiciye erotik ses | Bekçi recall odaklı; müzikli aralıkta siyah ekran kapalı; şüphede atla |
| Whisper uydurması (müzik/sessizlikte) | Sözlü filtre yanlış karar | `vad_filter`, düşük `avg_logprob` satırlarını at |
| Render'da ekleme altyazı/ses kaymasına yol açar | Senkron bozulur | Adım 5'teki süre eşitliği testleri; ekleme olmadan eski yol korunur |
| Sözlü içerik kararının tutarsızlığı | Aynı film farklı atlanır | Gerekçe alanı, sonuç önbelleği (aynı altyazı → aynı karar), kullanıcı onay sayfası |
