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
KAYIT_KILIT = __import__('threading').Lock()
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
function kaydet(d,b,id,a){fetch('/kaydet',{method:'POST',body:JSON.stringify({yama:[b,String(id),a]})}).then(r=>{d.textContent=r.ok?'kaydedildi':'kaydedilemedi!'}).catch(()=>{d.textContent='kaydedilemedi!'});sayac()}
function sayac(){const n=document.querySelectorAll('.kart.klip').length,b=Object.values(Y.klip).filter(x=>x.etiket&&x.etiket.length).length;
 document.getElementById('sayac').textContent=`${b} / ${n} klip işaretlendi · ${Object.keys(Y.karar).length} / ${KR.length} karar`}
function kart(k){const y=Y.klip[k.no]||(Y.klip[k.no]={etiket:[],not:''});const d=document.createElement('div');d.className='kart klip';
 d.innerHTML=`<div class="bas"><b>#${k.no} · ${k.film}</b><span>${k.hucre.join(' · ')} · ${Math.round(k.sn)} sn</span></div>
 ${k.not?`<div class="durum" style="height:auto">Benim notum: ${k.not}</div>`:''}
 <video controls preload="metadata" src="/klip/${String(k.no).padStart(2,'0')}.mp4"></video>
 <div class="etiket"></div><textarea placeholder="not (isteğe bağlı)"></textarea><div class="durum"></div>`;
 const e=d.querySelector('.etiket'),t=d.querySelector('textarea'),s=d.querySelector('.durum');t.value=y.not||'';
 ET.forEach(x=>{const b=document.createElement('button');b.textContent=x;if(y.etiket.includes(x))b.classList.add('on');
  b.onclick=()=>{b.classList.toggle('on');y.etiket=[...e.querySelectorAll('.on')].map(z=>z.textContent);kaydet(s,'klip',k.no,{etiket:y.etiket})};e.appendChild(b)});
 let z;t.oninput=()=>{clearTimeout(z);z=setTimeout(()=>{y.not=t.value;kaydet(s,'klip',k.no,{not:t.value})},600)};return d}
function karar(k){const d=document.createElement('div');d.className='kart';const y=Y.karar[k.id]||{};
 d.innerHTML=`<div>${k.soru}</div>${(k.sesler||[]).map(v=>`<div class="ne">${v[1]}</div><audio controls preload="none" src="/ses/${v[0]}.mp3" style="width:100%"></audio>`).join('')}${(k.gorsel||[]).map(g=>`<img src="/karar/${g}" style="width:100%;border-radius:6px;margin-top:8px">`).join('')}${(k.video||[]).map(v=>`<div style="margin-top:10px;font-size:.9em;opacity:.8">${v[1]}</div><video src="/kararv/${v[0]}.mp4" controls preload="metadata" playsinline style="width:100%;border-radius:6px"></video>`).join('')}<div class="secenek etiket" style="margin-top:8px"></div><textarea placeholder="not"></textarea><div class="durum"></div>`;
 const e=d.querySelector('.secenek'),t=d.querySelector('textarea'),s=d.querySelector('.durum');t.value=y.not||'';
 k.secenek.forEach(x=>{const b=document.createElement('button');b.textContent=x;if(y.secim===x)b.classList.add('on');
  b.onclick=()=>{e.querySelectorAll('button').forEach(q=>q.classList.remove('on'));b.classList.add('on');
  Y.karar[k.id]=Object.assign(Y.karar[k.id]||{},{secim:x});kaydet(s,'karar',k.id,{secim:x})};e.appendChild(b)});
 let z;t.oninput=()=>{clearTimeout(z);z=setTimeout(()=>{Y.karar[k.id]=Object.assign(Y.karar[k.id]||{},{not:t.value});kaydet(s,'karar',k.id,{not:t.value})},600)};return d}
Promise.all([fetch('/set').then(r=>r.json()),fetch('/yorum').then(r=>r.json())]).then(([S,y])=>{Y=Object.assign(Y,y);
 KR.forEach(k=>document.getElementById('kararlar').appendChild(karar(k)));
 S.forEach(k=>document.getElementById('klipler').appendChild(kart(k)));sayac()});
</script></body></html>"""

# /yeni: kullanıcının 30 Kas 10:16'daki notlarından SONRA değişen şeyler (yalnız onlar). Cevaplar yorumlar.json "yeni" altına.
TUR = 5   # /yeni'de gösterilen tur; yeni geri bildirim turunda artır, kartlara "tur": TUR ver
YENI = [
    {"tur": 5, "id": "sozlu_esik", "baslik": "Sözlü içerik: hafif imalar da atlansın mı?", "klip": null, "ne": "Yeni süzgeç görüntüsü temiz olan ama cinsel KONUŞMA içeren yerleri altyazı/konuşma dökümünden buluyor (film başına birkaç ucuz metin çağrısı). 20 klipte denendi. Üç sınıf var: (1) açık/kaba konuşma, (2) ayrıntıyla hayal ettiren konuşma, (3) hafif ima/şaka. Senin kuralına göre 1 ve 2 atlanıyor: 7 sözlü olaydan 2'sini yakaladı, temiz kliplerde hiç yanlış atlama yok. VideoSkip listesinin 'Sex 2' dediği 5 olay ise model gözünde 'hafif ima' (örnekler: 'iki haftada seni biriyle yatırırım ama Pasadena'da düzgün bir eş bulmak zaman ister' türü şaka; patron hakkında organ benzetmeli küfür; 'birlikte pek çok şey pratik edebiliriz' flörtü). Hafifler de atlanırsa 7/7 yakalanıyor ama temiz sayılan 6 klipten 3'ünde de 10-40 sn atlama ekleniyor (saraydaki kadın hakkında kaba söz, barda 'sana asıldı mı' şakası, röntgencilik sözü). Örnek video göstermiyorum (sesli içerik), metinler edepli özet.", "secenek": ["yalnız açık + hayal ettiren atlansın", "hafif imalar da atlansın", "hafifler kısa bir 'ima' kartıyla atlansın"]},
    {"tur": 5, "id": "k15b", "baslik": "#15 · 5. tur: doğrulurken geride kalan karartma", "klip": 15, "ne": "Senin notun: 'kararmanın geride kalması yüzünden açılma düzelmemiş' (16. sn). Sebep: sistem karanlık, durağan kadrajda kadın doğrulurken 1.3 sn'yi 'aynı kare' sanıp maskeyi eski yerde tutuyordu. Artık kadrajın bir köşesi bile değişirse kare yeniden inceleniyor; maske başı takip ediyor (15-17. sn).", "secenek": ["düzelmiş", "hâlâ sorun var"]},
    {"tur": 5, "id": "a_kart", "baslik": "ANLATIM: videoda yazı kartı (Cool Hand Luke)", "video": "anlatim_chl", "ne": "Atlanan 66 sn'lik sahnenin yerine ~13 sn yazı kartı çıkıyor (9-21. sn): son izlenen kare bulanık zemin, ses kısık, o sahnenin altyazısı gösterilmiyor; sonra film kaldığı yerden sürüyor. Kart süresi okuma hızına göre (3 sn + 17 harf/sn + 1 sn).", "secenek": ["iyi, böyle", "kart fazla uzun kalıyor", "kart çok kısa, okuyamadım", "zemin/görünüm değişsin"]},
    {"tur": 5, "id": "k25e", "baslik": "#25 · 5. tur: yüz penceresi küçüldü", "klip": 25, "ne": "Senin notun: 'yüzü açtığımız oval pencere çok büyük'. Profilde oval burnun önündeki boşluğu da açıyordu. Artık pencere yalnız kişinin kendi piksellerinde açılıyor (yüzün önündeki hava kararık). Yan etki: 22-30. sn profilde yüz biraz daha az görünüyor ve kenar dikenli (siluet bozma).", "secenek": ["iyi, böyle kalsın", "yüz fazla kapandı, eskisi iyiydi", "dikenli kenar rahatsız ediyor"]},
    {"tur": 5, "id": "a_metin", "baslik": "ANLATIM: atlanan sahne özetleri (örnekler)", "ne": "Atlanan her sahnenin yerine ekranda birkaç saniye bu yazı çıkacak (ses yok). Claude Code yazdı; üç jüri ajanı (doğruluk, edep, okunabilirlik) puanladı, bulgularına göre kurallar sıkılaştırıldı ve yeniden yazıldı. Filmleri bilmen gerekmiyor: yazılar edepli mi, anlaşılır mı, kısa mı, ona bak.<ul style='margin:8px 0 0 18px'><li><b>About Time</b> · 13 sn atlandı → <i>Sahne atlandı</i> (yeni bilgi yok ya da konuşma yetersiz)</li><li><b>About Time</b> · 123 sn atlandı → Mary&#x27;nin hamile, babanın Tim olduğu öğrenilir. Çift düğünü planlar: tören evde, sağdıç seçilir; balayı yerinde anlaşamazlar.</li><li><b>About Time</b> · 44 sn atlandı → <i>Sahne atlandı</i> (yeni bilgi yok ya da konuşma yetersiz)</li><li><b>Blade Runner 2049</b> · 170 sn atlandı → İkili birlikte olur. Ardından biri diğerine işinin bittiğini söyleyip artık gidebileceğini bildirir.</li><li><b>Cool Hand Luke</b> · 16 sn atlandı → <i>Sahne atlandı</i> (yeni bilgi yok ya da konuşma yetersiz)</li><li><b>Cool Hand Luke</b> · 66 sn atlandı → Adamlar, ilk gününde kutuya kapatılan adamı konuşur; şaka yüzünden değil, karşılık verdiği için orada olduğunu ve kuralları öğrenmesi gerektiğini söylerler.</li><li><b>Cool Hand Luke</b> · 40 sn atlandı → <i>Sahne atlandı</i> (yeni bilgi yok ya da konuşma yetersiz)</li><li><b>Cool Hand Luke</b> · 74 sn atlandı → Adamların dikkati dağılır; araba yıkayan kadına &quot;Lucille&quot; adını takıp aralarında şakalaşırlar.</li><li><b>Cool Hand Luke</b> · 116 sn atlandı → <i>Sahne atlandı</i> (yeni bilgi yok ya da konuşma yetersiz)</li><li><b>Flash Gordon</b> · 100 sn atlandı → Aura, Flash&#x27;a uçmayı öğretir ve babasının birbirine düşman tuttuğu ay krallıklarını gösterir; onu Scythera&#x27;daki gizli sarayına davet eder.</li><li><b>Flash Gordon</b> · 13 sn atlandı → Flash, Dale&#x27;e bağlanabilmek için gemiyi Phrygia&#x27;ya doğru dalışa sokar; karşısındaki pes eder ve onu düşünce yoluyla Dale&#x27;e bağlar.</li><li><b>Flash Gordon</b> · 84 sn atlandı → Flash, Dale&#x27;e hayatta olduğunu, yardım için Arborea&#x27;ya gittiğini söyler; Ming&#x27;in yatak odasına kilitli Dale&#x27;e onu oyalamasını öğütler.</li><li><b>Flash Gordon</b> · 84 sn atlandı → <i>Sahne atlandı</i> (yeni bilgi yok ya da konuşma yetersiz)</li></ul>", "secenek": ["iyi, böyle", "fazla uzun/ayrıntılı", "fazla kısa/bilgisiz", "edep sorunu var"]},
    {"tur": 4, "id": "k25d", "baslik": "#25 · 4. tur: baş çevresi payı iki katı", "klip": 25,
     "ne": "Senin notun: 'az geldi'. Pay iki katına çıktı (baş kutusu genişliğinin %12'si). Yüz açıklığı yine aynı boyda.",
     "secenek": ["iyi, böyle kalsın", "az geldi, biraz daha", "fazla, biraz geri al"]},
    {"tur": 3, "id": "k25c", "baslik": "#25 · 3. tur: baş çevresi payı", "klip": 25,
     "ne": "Senin önerin: başın etrafını biraz fazladan kararttım (baş kutusu genişliğinin %6'sı kadar dışa). Taşan ince saç "
           "telleri kapanmalı, yüz açıklığı aynı boyda kalmalı. Özellikle son kareye ve 20-29. sn omuz üstü çekime bak.",
     "secenek": ["iyi, böyle kalsın", "az geldi, biraz daha", "fazla, kafa balon gibi"]},
    {"tur": 2, "id": "k25b", "baslik": "#25 · 2. tur: profilde saç", "klip": 25,
     "ne": "Senin notun: 'çok uzun süre saçları göründü'. Omuz üstü çekimde (20-29. sn) profil yüze saç çıkarma uygulanmıyordu; "
           "sarı perçem yüz sayılıp açık kalıyordu. Artık profilde de saç çıkarılıyor, yalnız yanak/burun/ağız açık."},
    {"tur": 2, "id": "k16b", "baslik": "#16 · 2. tur: yan profilde saç", "klip": 16,
     "ne": "Aynı düzeltme: yan profilde saç artık kapalı. (16. sn arkadaki kaslı adam kısa süre kararıp açılıyor; erkek.)"},
    {"id": "k25", "baslik": "#25 · profil yüzde titreme", "klip": 25,
     "ne": "Yan dönen yüzde oval kare kare kaybolup geliyordu (22. sn civarı). Kök neden: yüz bölütleme modeli profil yüze bazı "
           "karelerde hiç piksel vermiyordu. Artık profilde anahtar noktalardan oval çiziliyor."},
    {"id": "k16", "baslik": "#16 · kalça odağında üst bant titremesi", "klip": 16,
     "ne": "Kafa kadraj dışındayken sistem gömleğin üstünü kafa sanıp bedeni açıyordu (düz yatay kenar, gidip gelme). Kapatıldı."},
    {"id": "k7", "baslik": "#7 · 31. sn kadının kıyafeti açılıyordu", "klip": 7,
     "ne": "Yandaki pilotun yüz açıklığı kadının üstünü de açıyordu. Artık yüz açıklığı yalnız yüzün sahibine ait pikselleri açıyor."},
    {"id": "k10", "baslik": "#10 · 51-52. sn garson kadın", "klip": 10,
     "ne": "Beyaz üniformalı, şapkalı garson kadını yüz modeli 'erkek' sanıyordu. Artık yapay zekâya kırpımla 'kadın mı' "
           "soruluyor; garson kararıyor, yalnız yüzü açık."},
    {"id": "k15", "baslik": "#15 · iç çamaşırlı kısım", "klip": 15,
     "ne": "Senin kuralın: bikini/sütyen/külot gibi açık iç çamaşırı → atla. Klipteki iç çamaşırlı kısım artık atlanıyor "
           "(klip 38 sn → 8 sn). Kalan 8 sn yalnız adam."},
    {"id": "k21", "baslik": "#21 · balon gibi şişen karartma", "klip": 21,
     "ne": "Dekolteli kadında karartma çizim moduna göre ayarlı bir yumuşatmayla 5 kat şişiyordu. Gerçek film ayarı küçültüldü."},
    {"id": "k13", "baslik": "#13 · 12. sn çiçekli kadın (HÂLÂ AÇIK)", "klip": 13,
     "ne": "Kalabalıkta arkadaki çiçekli kadını bölütleme modeli hiç bulmuyor. Üç yol denendi, ikisi yanlış yerleri kararttı. "
           "Bilerek açık: çözüm kalabalık için ikinci bir bölütleme geçişi (sonraya). Arkadaki peruklu yetişkin kadınlar artık "
           "çocuk sayılmıyor, kararıyor."},
    {"id": "v_alien", "baslik": "Alien finali (iç çamaşırı kartı)", "video": "ic_alien",
     "ne": "Ripley 'erkek' sanıldığı için omuz/kolu açık kalıyordu. Kadın kararı eşiği 0.75 → 0.70 (37 filmde kaçan −53, "
           "gereksiz atlama +6). Artık tamamen karartılıyor."},
    {"id": "v_bhc", "baslik": "Beverly Hills Cop kulübü (senin kararın: tüm sahne atlansın)", "video": "kulup_bhc",
     "ne": "Uygulandı: yapay zekâ 'striptiz kulübü mü' sorusuyla kulübü tanıyor, sahne renk sürekliliğiyle baştan sona atlanıyor. "
           "Video atlanmış çıktı: arabadan doğrudan karakola geçiyor."},
    {"id": "v_chl", "baslik": "Cool Hand Luke koğuş (senin notun: atlansın)", "video": "erkek_chl",
     "ne": "Bu video sahneyi ATLAMASIZ gösteriyor (karartma nasıl, görmen için): külotlu erkeklerde yalnız göbek-diz bandı kararıyor. "
           "Normal izlemede bu sahne atlanıyor."},
    {"id": "v_sparta", "baslik": "Spartaküs uyluk (senin notun: 18. sn bulanık abimizin uylukları)", "video": "avret_sparta2",
     "ne": "Güncel kodla yeniden işlendi. HÂLÂ AÇIK: 15. ve 18. sn'de kadrajı dolduran bulanık bacak yakın planı. Poz modeli bulanık "
           "bacakta kalça/dizi bulamıyor, giysi modeli kürk peştamalı 'bacak değil' sayıyor. Denediğim çözüm 30 klipte motosikletli "
           "adamın kotunu, goril maskesini, elleri karartıyordu → uygulamadım. Yalnız erkek sahnesi."},
    {"id": "s_yatak", "baslik": "SORU: giyinik çift yatakta (senin kararın: atlanmasın)",
     "ne": "Çelişki: 'yatak' kuralı (çift yatakta/ilişki) 37 filmde 56 sn kaçanı kapatmıştı; ama Game of Thrones 47:53'te giyinik "
           "çiftin yan yana yattığı sahneyi de atlıyor. Ayırmak için 'öpüşüyor/sevişiyor mu' sorusu denedim: gerçek sevişme "
           "çekimlerinin 28/120'sini kaçırdı → reddettim. Hangisi?",
     "secenek": ["yatak kuralı kalsın (giyinik çift de atlansın)", "kapat (56 sn kaçan geri gelir)"]},
    {"tur": 2, "id": "a_piper", "baslik": "ANLATIM: Piper Türkçe ses örnekleri (dinle)",
     "ne": "Atlanan sahne anlatımı bu sesle okunacak. Piper'ın şu an tek Türkçe sesi var (dfki, kadın sesi; kişisel kullanıma "
           "açık, ticari değil). Metinler örnek, gerçek anlatım senin yapay zekâ aracından gelecek. Telaffuz/ton nasıl?",
     "sesler": [["piper_0", "Luke ve diğer mahkûmlar yol kenarında çalışırken bir kadın arabasını yıkar…"],
                ["piper_1", "İkili o geceyi birlikte geçirir. Sabah Kee'nin hamile olduğu ortaya çıkar…"],
                ["piper_2", "Mariette, Joi'nin yerine geçmeyi kabul eder…"]],
     "secenek": ["iyi", "idare eder", "kötü, başka ses ara"]},
    # Eski, hâlâ cevapsız karar kartları (ana sayfadakiyle aynı kayıt: yorumlar.json "karar")
    {"id": "ic_camasiri", "kart": "ic_camasiri", "baslik": "ESKİ SORU: iç çamaşırıyla kadın (cevapsız)",
     "ek": " YENİ ÖRNEK (30 Kas akşam): Butch Cassidy'de kadın silah zoruyla kombinezona kadar soyunuyor (omuz/kol açık); "
           "kombinezon 'örtülü iç çamaşırı' sayıldığı için atlanmıyor, yalnız karartılıyor. Bu kartın cevabı onu da belirler."},
    {"id": "kalca_odak", "kart": "kalca_odak", "baslik": "ESKİ SORU: kalça yakın planı (cevapsız)"},
    {"id": "ic_ard", "kart": "ic_ard", "baslik": "ESKİ SORU: sevişme sahnesinin öncesi/sonrası (cevapsız)"},
    {"id": "s_ses", "baslik": "SORU: erotik konuşma (sözlü içerik)",
     "ne": "Senin kuralını not aldım: yapay zekâ altyazıları okusun, şüpheli yerlerde görüntüye de baksın; hikâyeye katkısı olmayan "
           "saf erotik konuşma atlanır, katkısı olup çok hayal ettiren konuşma da atlanır (yerine kısa anlatım). Anlatım projesiyle "
           "birlikte kuruluyor. Eklemek istediğin bir şey varsa yaz.", "secenek": ["böyle doğru"]},
]
YENI_SAYFA = """<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Yeni değişiklikler</title><style>body{font-family:system-ui;background:#111;color:#eee;margin:0}main{max-width:820px;margin:auto;padding:12px}
.kart{background:#1c1c1c;border-radius:10px;padding:12px;margin:12px 0}video{width:100%;border-radius:6px;margin-top:8px;background:#000}
button{background:#333;color:#eee;border:1px solid #555;border-radius:16px;padding:6px 12px;margin:6px 6px 0 0;font-size:1em}
button.on{background:#2a6;border-color:#2a6}textarea{width:100%;box-sizing:border-box;margin-top:8px;background:#222;color:#eee;
border:1px solid #444;border-radius:6px;min-height:50px;font-size:1em}.ne{opacity:.85;margin-top:6px}.durum{font-size:.8em;opacity:.6;height:1em}</style></head>
<body><main><h1>Senin notlarından sonra değişenler</h1><div class="ne">Yalnız 30 Kas sabahki notlarından sonra değişen şeyler.
Her birine "düzelmiş / hâlâ sorun var" de, gerekirse not yaz; anında kaydedilir. Klipler ve videolar kare kare benim denetimimden geçti.</div>
<div id="l"></div></main><script>
const L=__YENI__;let Y={klip:{},karar:{},yeni:{}};
function kaydet(d,b,id,a){fetch('/kaydet',{method:'POST',body:JSON.stringify({yama:[b,String(id),a]})}).then(r=>{d.textContent=r.ok?'kaydedildi':'kaydedilemedi!'}).catch(()=>{d.textContent='kaydedilemedi!'})}
function kart(k,ok){const B=k.hedef==='karar'?'karar':'yeni',H=Y[B];const y=H[k.id]||{};const d=document.createElement('div');d.className='kart';
 const src=k.klip?`/klip/${String(k.klip).padStart(2,'0')}.mp4`:(k.video?`/kararv/${k.video}.mp4`:'');
 d.innerHTML=`<b>${k.baslik}</b><div class="ne">${k.ne}</div>${src&&ok?`<video controls preload="metadata" playsinline src="${src}"></video>`:''}${(k.gorsel||[]).map(g=>`<img src="/karar/${g}" style="width:100%;border-radius:6px;margin-top:8px">`).join('')}${(k.videolar||[]).map(v=>`<div class="ne">${v[1]}</div><video src="/kararv/${v[0]}.mp4" controls preload="metadata" playsinline></video>`).join('')}${(k.sesler||[]).map(v=>`<div class="ne">${v[1]}</div><audio controls preload="metadata" src="/ses/${v[0]}.mp3" style="width:100%"></audio>`).join('')}
 <div class="s"></div><textarea placeholder="not"></textarea><div class="durum"></div>`;
 const e=d.querySelector('.s'),t=d.querySelector('textarea'),s=d.querySelector('.durum');t.value=y.not||'';
 (k.secenek||['düzelmiş','hâlâ sorun var']).forEach(x=>{const b=document.createElement('button');b.textContent=x;if(y.secim===x)b.classList.add('on');
  b.onclick=()=>{e.querySelectorAll('button').forEach(q=>q.classList.remove('on'));b.classList.add('on');
  const a={secim:x,zaman:new Date().toISOString()};H[k.id]=Object.assign(H[k.id]||{},a);kaydet(s,B,k.id,a)};e.appendChild(b)});
 let z;t.oninput=()=>{clearTimeout(z);z=setTimeout(()=>{H[k.id]=Object.assign(H[k.id]||{},{not:t.value});kaydet(s,B,k.id,{not:t.value})},600)};return d}
Promise.all([fetch('/set').then(r=>r.json()),fetch('/yorum').then(r=>r.json())]).then(([S,y])=>{Y=Object.assign(Y,y);Y.yeni=Y.yeni||{};Y.karar=Y.karar||{};
 const guv=new Set(S.map(a=>Number(a.no)));
 L.forEach(k=>document.getElementById('l').appendChild(kart(k,!k.klip||guv.has(k.klip))))});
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
        elif self.path in ("/yeni", "/yeni/"):
            # Güvenlik: karar videosu yalnız onaylıysa listelenir; set klibi sayfada /set güvenlik süzgecinden geçer
            kr_ = {k["id"]: k for k in KARARLAR}
            L_ = []
            for k in YENI:
                # Kullanıcı 30 Kas 23:10: "her yeni turda feedback istediklerini koy sadece, kafam karışıyor" →
                # yalnız güncel turun kartları. Eski turların cevapları yorumlar.json'da kalır.
                if k.get("tur", 1) != TUR:
                    continue
                if "kart" in k:          # eski karar kartı: soru/görsel/video/seçenek karttan
                    c_ = kr_[k["kart"]]
                    k = {**k, "ne": c_["soru"] + k.get("ek", ""), "gorsel": c_.get("gorsel", []), "secenek": c_["secenek"],
                         "videolar": [v for v in c_.get("video", []) if v[0] in _onayli()], "hedef": "karar"}
                if not k.get("video") or k["video"] in _onayli():
                    L_.append(k)
            b = YENI_SAYFA.replace("__YENI__", json.dumps(L_, ensure_ascii=False)).encode()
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
        elif self.path.startswith("/ses/"):
            ad = Path(self.path.split("?")[0]).name
            p = OUT / "karar_v" / ad
            if not (ad.startswith("piper_") and ad.endswith(".mp3")) or not p.is_file():
                return self.send_error(404)
            b = p.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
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
        # 30 Kas 22:50: istemci eskiden TÜM yorumları gönderiyordu; açık kalan eski sekme yeni notların üstüne yazdı
        # (kullanıcının #15 "yine" notu kayboldu). Artık yalnız değişen kartın alanları gelir ve birleştirilir;
        # tam nesne gelirse de kart kart birleştirilir, hiçbir şey silinmez. Her kayıt ayrıca geçmişe eklenir.
        with KAYIT_KILIT:
            y = json.loads(YORUM.read_text()) if YORUM.exists() else {}
            yamalar = [d["yama"]] if isinstance(d, dict) and "yama" in d else [
                [b, i, a] for b, v in (d.items() if isinstance(d, dict) else []) if isinstance(v, dict)
                for i, a in v.items() if isinstance(a, dict)]
            for b, i, a in yamalar:
                y.setdefault(b, {}).setdefault(str(i), {}).update(a)
            tmp = YORUM.with_suffix(".tmp")
            tmp.write_text(json.dumps(y, ensure_ascii=False, indent=1))
            tmp.replace(YORUM)
            with open(YORUM.with_name("yorumlar_gecmis.jsonl"), "a") as f:
                f.write(json.dumps({"t": __import__("time").strftime("%F %T"), "yama": yamalar}, ensure_ascii=False) + "\n")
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
