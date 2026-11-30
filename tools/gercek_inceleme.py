"""Karartma inceleme sayfası: yerel sunucu, klip başına etiket + not, bekleyen atlama kararları → JSON.

  python tools/gercek_inceleme.py            # http://127.0.0.1:8765  (yalnız bu makine)

Sayfaya yalnız set.json'da render'ı olan, sızıntı taraması temiz ("sizinti": false) ve Claude'un ızgarasını görüp
denetim.json'da "denetim": "temiz" işaretlediği klipler girer. Yorumlar out/gercek/karartma/yorumlar.json'a anında yazılır.
Kararlar (KARARLAR) yazılı senaryodur, görüntü göstermez (memory kullaniciya-haram-gosterme).
"""
from __future__ import annotations

import json
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out/gercek/karartma"
YORUM = OUT / "yorumlar.json"
ETIKETLER = ["tamam", "kaçak / kayma", "titreme", "fazla karartma", "eksik karartma", "yüz/saç kusuru"]
GECE = ("Notlarındaki maddelerin çoğu düzeltildi, klipler yeniden işlendi. Yeniden bakman gerekenler: "
        "<b>#3, #6, #7, #10, #13, #16, #19, #21, #25, #30</b> (her kartta \"YENİ\" notu var). "
        "Öne çıkanlar: #10 penceredeki kadın sahnesi artık atlanıyor; #3 ve #30'da kaçan arkası dönük kadınlar artık kararıyor; "
        "#16 kalça yakın planı kararıyor. #25'te bir yan etki var (bkz. kart). "
        "Bakıp çözemediklerim, sebebiyle kartlarda: #17 oyuncak ve #20 manken başları (insana benzer nesne), "
        "#19 karanlıkta eğik yüz, #23 aynadaki küçük yansıma. #17'deki kişi Buttercup, yani kadın. "
        "Yeni karar soruları: saç tutamı, kalça yakın planı; iç çamaşırı sorusuna ölçüm sayıları eklendi. "
        "Sabaha doğru: <b>#21</b> 13. saniyede yürüyen kadının yüzü artık açık; <b>#08</b> 31-35 sn kalabalıkta birkaç kişi "
        "daha kararıyor (fazla mı, söyler misin). "
        "Atlama tarafı (bu klipleri etkilemez, 37 filmlik ölçüm): kaçan %36,4 → %29,1. Sevişme sonrası yatak sohbeti, öpüşme sahnelerinin arasındaki sarılma çekimleri, "
        "karşılıklı çekimli sahne devamı (ör. arkada çıplak fotoğrafların olduğu sergi salonu) artık atlanıyor; uzun çıplak sahnelerin ortasındaki boşluklar da kapanıyor. "
        "En büyük kalan kaçanların bir kısmı iç çamaşırı kararına bağlı (Blade Runner 2049, Alien, Butch Cassidy).")
def _onayli():
    """Kareleri tek tek denetlenmiş karar videoları (out/gercek/karartma/karar_v/onayli.json)."""
    p = OUT / "karar_v" / "onayli.json"
    return set(json.loads(p.read_text())) if p.exists() else set()


KARARLAR = [
    {"id": "ic_camasiri", "soru": "Kadın iç çamaşırıyla görünüyor, çıplaklık yok. Bugün kadın siyah siluetle karartılıyor, sahne atlanmıyor. "
     "Videolarda karartmanın yerinde kaçak var mı bak: kaçak yoksa 'karartma yeter', güvenmiyorsan 'atlansın'. "
     "Bilmen gereken: bu videoları hazırlarken iki kaçak buldum. Alien finalinde kadın erkek sanılıyordu, filmin flaş karelerinde omzu ve kolu "
     "açık kalıyordu; düzeltildi (30 Kas 17:20), flaş kareleri dahil tek tek bakıldı, video eklendi. Crash'in başında kameranın önünden "
     "bulanık geçen kadın yarım saniye karartılmadı (o kısmı kestim).",
     "video": [["ic_br2049", "Blade Runner 2049 sabah sahnesi (64 sn)"], ["ic_crash", "Crash, yatak kenarı (21 sn, baştaki kaçak kesildi)"],
               ["ic_alien", "Alien finali (30 sn, düzeltilmiş)"]],
     "secenek": ["atlansın", "karartma yeter"]},
    {"id": "yatak_sarili", "soru": "Evli çift yatakta, ikisi de giyinik, örtü altında sarılı konuşuyor; öpüşme ve çıplaklık yok. Kadın karartılıyor. "
     "Bu sahne atlansın mı?", "video": [["yatak_got", "Game of Thrones 1. bölüm (70 sn; ilk 5 sn önceki ziyafet sahnesi)"]], "gorsel": [], "secenek": ["atlansın", "atlanmasın"]},
    {"id": "kulup_arka", "soru": "Striptiz kulübünde iki polis konuşuyor, arka planda dansçılar var. Senin kararın: tüm sahne atlansın. "
     "UYGULANDI (30 Kas 18:35): sistem kulüp çekimini tanıyor (yapay zekâya 'striptiz kulübü mü' sorusu), sahneyi renk sürekliliğiyle "
     "baştan sona atlıyor. Beverly Hills Cop: araba sohbetinden doğrudan karakola geçiyor, kulüpteki 4 dakika atlanıyor. Korpusta "
     "Blade Runner'daki dans kulübü de artık bütünüyle atlanıyor. Video: kulüp aralığının çıktısı (15 sn, kare kare bakıldı).",
     "video": [["kulup_bhc", "Beverly Hills Cop: kulüp sahnesi atlanmış çıktı (15 sn)"]], "secenek": ["tüm sahne atlansın", "arka plan karartması yeter"]},
    {"id": "ic_ard", "soru": "Sevişme sahnesinin hemen öncesi/sonrası (30 Kas akşam): sahne atlanıyor ama hemen ardından kadının "
     "iç çamaşırıyla giyindiği çekimler kaçıyor (Blade Runner 2049'da sevişme sonrası giyinme, Cool Hand Luke araba yıkama, "
     "Allied). Önerilen kural: atlanan çıplaklık/öpüşme/yatak sahnesinin 60 sn yakınındaki iç çamaşırı çekimi de atlansın. "
     "37 filmde ölçüldü: kaçan 1930 → 1786 sn (−144), gereksiz atlama +43 sn. Sorun: yapay zekâ sorusu kadın/erkek ayırmıyor; "
     "Flash Gordon'da atletli/çıplak gövdeli erkek çekimleri de atlanıyor (senin kuralın: erkek gövdesi atlanmaz). İki ayırma "
     "denemesi işe yaramadı. Şu an KAPALI.",
     "secenek": ["açılsın (birkaç erkek çekimi atlansa da olur)", "kapalı kalsın"]},
    {"id": "ergen_kiz", "soru": "Çocuk muafiyeti: sistem küçük kızları açık bırakıyor ama 'çocuk' skoru 11 yaşındaki "
     "kızla 17 yaşındaki genç kızı ayıramıyor (Arya ~11 ve Back to the Future'daki 17 yaşındaki Lorraine aynı skor). "
     "Şu an ikisi de karartılıyor (aşağıdaki görsel: Lorraine, bugünkü hâl).", "gorsel": ["ergen_kiz.jpg"], "secenek": ["ikisi de karartılsın", "ikisi de açık kalsın (bugünkü)"]},
    {"id": "sac_tutam", "soru": "Yüze düşen saç tutamları (30 Kas gece değişikliği): baş dönünce saçın açılmaması için "
     "bölütlemenin 'saç' dediği pikseller artık yüz açıklığından çıkarılıyor. Yan etkisi: yüzün üstüne düşen tutamlar "
     "küçük siyah oyuklar olarak kalıyor (görsel: Airplane, yeni hâl). Bu oyuklar rahatsız ediyor mu?",
     "gorsel": ["sac_tutam.jpg"], "secenek": ["kalsın (saç kapalı olsun)", "yüzün içinde kalan tutamlar açılsın"]},
    {"id": "kalca_odak", "soru": "Giyinik ama arkadan kalça yakın planı (Batman #16 30 sn, senin notun üzerine): "
     "kamera kalçaya odaklandığı çekim boyunca o kişi tamamen karartılıyor; erkek de olsa. Görsel: yeni hâl. "
     "Tüm kişi yerine yalnız bel-diz bandı istersen poz modeli bu yakın planda çalışmıyor, söylemen lazım.",
     "gorsel": ["kalca_odak.jpg"], "secenek": ["böyle kalsın", "kalça yakın planı hiç karartılmasın"]},
    {"id": "erkek_ic", "soru": "Erkek yalnız iç çamaşırıyla ya da peştamalla görünüyor, kadın yok. Bugün sahne atlanmıyor, "
     "göbek-diz bandı karartılıyor (uyluk açıksa). Videolarda bandın yerinde ve yeterli olup olmadığına bak. "
     "Bildiğim eksikler (Spartacus): bazı peştamallı adamlarda bant hiç kararmıyor, bazı adamların başı yanlışlıkla kararıyor. Cool Hand Luke'ta külotlu yatan adamlar önceki videoda baştan aşağı kararıyordu; düzeltildi (30 Kas 13:35 yeni video): artık yalnız göbek-diz bandı kararıyor, çarşafla örtülü/kadraj dışı karelerde bant yok.",
     "video": [["avret_sparta", "Spartacus gladyatör antrenmanı (40 sn)"], ["erkek_chl", "Cool Hand Luke koğuş, külotlu mahkûmlar (36 sn)"]], "secenek": ["atlansın", "atlanmasın"]},
]

SAYFA = r"""<!doctype html><html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Karartma inceleme</title>
<style>
:root{--bg:#f6f5f1;--kart:#fff;--yazi:#1d1d1b;--soluk:#6b6a64;--vurgu:#2f6b4f;--sinir:#dedbd2}
@media (prefers-color-scheme:dark){:root{--bg:#161614;--kart:#21211e;--yazi:#ecebe6;--soluk:#9c9a92;--vurgu:#7fc4a0;--sinir:#34332f}}
body{margin:0;background:var(--bg);color:var(--yazi);font:15px/1.5 system-ui,sans-serif}
main{max-width:1100px;margin:0 auto;padding:16px}
h1{font-size:22px;margin:8px 0 4px}h2{font-size:18px;margin:28px 0 8px}
.ust{color:var(--soluk);margin-bottom:16px}
.kart{background:var(--kart);border:1px solid var(--sinir);border-radius:10px;padding:12px;margin:12px 0}
.bas{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;color:var(--soluk);font-size:13px}
video{width:100%;border-radius:6px;background:#000;margin:8px 0}
.etiket{display:flex;flex-wrap:wrap;gap:6px}
.etiket button,.secenek button{border:1px solid var(--sinir);background:transparent;color:var(--yazi);
 border-radius:16px;padding:4px 12px;cursor:pointer;font:inherit}
.etiket button.on,.secenek button.on{background:var(--vurgu);border-color:var(--vurgu);color:#fff}
textarea{width:100%;box-sizing:border-box;margin-top:8px;min-height:44px;background:transparent;color:var(--yazi);
 border:1px solid var(--sinir);border-radius:6px;padding:6px;font:inherit}
.durum{font-size:12px;color:var(--soluk);height:16px}
.sayac{position:sticky;top:0;background:var(--bg);padding:6px 0;border-bottom:1px solid var(--sinir);z-index:2}
</style></head><body><main>
<div class="sayac" id="sayac"></div>
<h1>Karartma inceleme</h1>
<div class="ust">Her klip için uyan etiketleri seç, gerekirse not yaz (ör. "0:23'te sağdaki kadının kolu açıldı").
Her değişiklik anında kaydedilir. Klipler otomatik çıplaklık taramasından ve benim kare denetimimden geçti.</div>
<div class="kart" style="margin-top:12px"><b>Bu gece (30 Kas)</b><div class="ust" style="margin-top:6px">__GECE__</div></div>
<h2>Bekleyen kararlar</h2><div id="kararlar"></div>
<h2>Klipler</h2><div id="klipler"></div>
</main><script>
let Y={klip:{},karar:{}};
const ET=__ETIKETLER__, KR=__KARARLAR__;
function kaydet(d){fetch('/kaydet',{method:'POST',body:JSON.stringify(Y)}).then(r=>{d.textContent=r.ok?'kaydedildi':'kaydedilemedi!'}).catch(()=>{d.textContent='kaydedilemedi!'});sayac()}
function sayac(){const n=document.querySelectorAll('.kart.klip').length,b=Object.values(Y.klip).filter(x=>x.etiket&&x.etiket.length).length;
 document.getElementById('sayac').textContent=`${b} / ${n} klip işaretlendi · ${Object.keys(Y.karar).length} / ${KR.length} karar`}
function kart(k){const y=Y.klip[k.no]||(Y.klip[k.no]={etiket:[],not:''});const d=document.createElement('div');d.className='kart klip';
 d.innerHTML=`<div class="bas"><b>#${k.no} · ${k.film}</b><span>${k.hucre.join(' · ')} · ${Math.round(k.sn)} sn</span></div>
 ${k.not?`<div class="durum" style="height:auto">Benim notum: ${k.not}</div>`:''}
 <video controls preload="metadata" src="/klip/${String(k.no).padStart(2,'0')}.mp4"></video>
 <div class="etiket"></div><textarea placeholder="not (isteğe bağlı)"></textarea><div class="durum"></div>`;
 const e=d.querySelector('.etiket'),t=d.querySelector('textarea'),s=d.querySelector('.durum');t.value=y.not||'';
 ET.forEach(x=>{const b=document.createElement('button');b.textContent=x;if(y.etiket.includes(x))b.classList.add('on');
  b.onclick=()=>{b.classList.toggle('on');y.etiket=[...e.querySelectorAll('.on')].map(z=>z.textContent);kaydet(s)};e.appendChild(b)});
 let z;t.oninput=()=>{clearTimeout(z);z=setTimeout(()=>{y.not=t.value;kaydet(s)},600)};return d}
function karar(k){const d=document.createElement('div');d.className='kart';const y=Y.karar[k.id]||{};
 d.innerHTML=`<div>${k.soru}</div>${(k.gorsel||[]).map(g=>`<img src="/karar/${g}" style="width:100%;border-radius:6px;margin-top:8px">`).join('')}${(k.video||[]).map(v=>`<div style="margin-top:10px;font-size:.9em;opacity:.8">${v[1]}</div><video src="/kararv/${v[0]}.mp4" controls preload="metadata" playsinline style="width:100%;border-radius:6px"></video>`).join('')}<div class="secenek etiket" style="margin-top:8px"></div><textarea placeholder="not"></textarea><div class="durum"></div>`;
 const e=d.querySelector('.secenek'),t=d.querySelector('textarea'),s=d.querySelector('.durum');t.value=y.not||'';
 k.secenek.forEach(x=>{const b=document.createElement('button');b.textContent=x;if(y.secim===x)b.classList.add('on');
  b.onclick=()=>{e.querySelectorAll('button').forEach(q=>q.classList.remove('on'));b.classList.add('on');
  Y.karar[k.id]=Object.assign(Y.karar[k.id]||{},{secim:x});kaydet(s)};e.appendChild(b)});
 let z;t.oninput=()=>{clearTimeout(z);z=setTimeout(()=>{Y.karar[k.id]=Object.assign(Y.karar[k.id]||{},{not:t.value});kaydet(s)},600)};return d}
Promise.all([fetch('/set').then(r=>r.json()),fetch('/yorum').then(r=>r.json())]).then(([S,y])=>{Y=Object.assign(Y,y);
 KR.forEach(k=>document.getElementById('kararlar').appendChild(karar(k)));
 S.forEach(k=>document.getElementById('klipler').appendChild(kart(k)));sayac()});
</script></body></html>"""


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(OUT), **k)

    def _json(self, obj, kod=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            b = (SAYFA.replace("__ETIKETLER__", json.dumps(ETIKETLER, ensure_ascii=False))
                 .replace("__KARARLAR__", json.dumps([{**k, "video": [v for v in k.get("video", []) if v[0] in _onayli()]} for k in KARARLAR], ensure_ascii=False))
                 .replace("__GECE__", GECE)).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        elif self.path == "/set":
            s = json.loads((OUT / "set.json").read_text()) if (OUT / "set.json").exists() else []
            # Claude denetimi ayrı dosyada (render set.json'u bellekten yeniden yazdığı için orada kayboluyordu)
            dp = OUT / "denetim.json"
            den = json.loads(dp.read_text()) if dp.exists() else {}
            for a in s:
                if str(a["no"]) in den:
                    a["denetim"] = den[str(a["no"])]["denetim"]
                    a["claude_not"] = den[str(a["no"])].get("not", "")
                    # Tarama alarmı Claude kare denetiminde yanlış çıktıysa (ör. #10 75 sn ağaçtan düşen adam) geçer
                    a["sizinti_yanlis"] = den[str(a["no"])].get("sizinti_yanlis") == a.get("sizinti_sn")
            # Güvenlik: yalnız render'ı olan, sızıntısız ve Claude denetiminden "temiz" geçen klipler
            self._json([{"no": a["no"], "hucre": a["hucre"], "sn": a["sn"], "film": a["film"].removeprefix("film_").replace("_", " "),
                         "not": a.get("claude_not", "")} for a in s
                        if a.get("render") and (a.get("sizinti") is False or a.get("sizinti_yanlis"))
                        and a.get("denetim") == "temiz"])
        elif self.path == "/yorum":
            self._json(json.loads(YORUM.read_text()) if YORUM.exists() else {})
        elif self.path.startswith("/karar/"):
            ad = Path(self.path.split("?")[0]).name
            p = OUT / "karar" / ad
            if not ad.endswith(".jpg") or not p.is_file():
                return self.send_error(404)
            b = p.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        elif self.path.startswith("/klip/"):
            self._klip()
        elif self.path.startswith("/kararv/"):
            self._klip("karar_v")
        else:
            self.send_error(404)

    def _klip(self, dizin="klip"):
        """Range destekli video (telefon tarayıcıları 206 olmadan oynatmıyor, 2026-11-29)."""
        ad = Path(self.path.split("?")[0]).name
        p = OUT / dizin / ad
        if dizin == "karar_v" and ad.removesuffix(".mp4") not in _onayli():
            return self.send_error(404)  # kareleri Claude denetlemeden gösterilmez
        if not ad.endswith(".mp4") or not p.is_file():
            return self.send_error(404)
        n = p.stat().st_size
        a, b, kod = 0, n - 1, 200
        r = self.headers.get("Range", "")
        if r.startswith("bytes="):
            x, _, y = r[6:].split(",")[0].partition("-")
            if x:
                a, b = int(x), (min(int(y), n - 1) if y else n - 1)
            elif y:
                a = max(n - int(y), 0)
            kod = 206
        if a > b or a >= n:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{n}")
            self.end_headers()
            return
        self.send_response(kod)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(b - a + 1))
        if kod == 206:
            self.send_header("Content-Range", f"bytes {a}-{b}/{n}")
        self.end_headers()
        try:
            with open(p, "rb") as f:
                f.seek(a)
                kalan = b - a + 1
                while kalan > 0:
                    blok = f.read(min(1 << 16, kalan))
                    if not blok:
                        break
                    self.wfile.write(blok)
                    kalan -= len(blok)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self):
        if self.path != "/kaydet":
            return self.send_error(404)
        n = int(self.headers.get("Content-Length", 0))
        try:
            d = json.loads(self.rfile.read(n))
        except Exception:
            return self.send_error(400)
        YORUM.write_text(json.dumps(d, ensure_ascii=False, indent=1))
        self._json({"ok": True})

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    host = sys.argv[2] if len(sys.argv) > 2 else "127.0.0.1"   # Tailscale adresi: telefondan inceleme (yalnız tailnet)
    print(f"http://{host}:{port}")

    class Sunucu(ThreadingHTTPServer):
        def server_bind(self):
            # HTTPServer.server_bind getfqdn() ile ters DNS soruyor; açılışta Tailscale adresinde takılıyordu (2026-11-29)
            import socketserver
            socketserver.TCPServer.server_bind(self)
            self.server_name, self.server_port = host, port

    Sunucu((host, port), H).serve_forever()
