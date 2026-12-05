"""Atlanan sahne anlatımı — kuyruk aşaması (research/anlatim/ARASTIRMA.md, prototip adım 1).

`decide` çıktısındaki atlamaları olaylara birleştirir ve her olay için WORK/anlatim/olay_NNN/istek.json yazar.
Kuyruk tek gerçek kaynaktır: kullanıcının kendi yapay zekâ aracı (Claude Code / Codex / opencode, headless ya da
MCP ya da elle) istek.json'u okuyup cevap.json yazar. Uygulama hiçbir LLM API'sine bağlanmaz; cevap.json yoksa render
eskisi gibi yalnız atlar.

Güvenlik: harness'e atlanan aralığın İÇİNDEN kare gitmez. Bağlam kareleri atlamadan hemen önceki ve hemen sonraki
İZLENEN çekimlerden seçilir ve karartılmış render'dan alınır (kareler(): render_video --only, GPU). Ham kaynak kare
asla kuyruğa yazılmaz.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

BIRLESTIR_SN = 2.0      # aralarında bundan kısa boşluk olan atlamalar tek olay
MIN_OLAY_SN = 6.0       # bundan kısa olay anlatılmaz (atlamaların medyanı 3 sn; kısa kesik için anlatım gürültü)
BAGLAM_SN = 30.0        # olayın öncesi/sonrası altyazı penceresi
KARE_PAY = 1.0          # bağlam karesi atlama kenarından bu kadar uzakta

CEVAP_SEMA = {
    "type": "object",
    "required": ["metin", "guven"],
    "properties": {
        "baslik": {"type": "string", "maxLength": 60},
        "metin": {"type": "string", "maxLength": 200},
        "goster": {"type": "boolean"},
        "guven": {"type": "number", "minimum": 0, "maximum": 1},
        "yeterli_bilgi": {"type": "boolean"},
        "reddedildi": {"type": "boolean"},
    },
}


def olaylar(scenes: list[dict], fps: float) -> list[dict]:
    """skip sahneleri → [{bas, son, n_atlama, kategoriler}] (BIRLESTIR_SN ile birleştirilmiş, MIN_OLAY_SN süzgeçli)."""
    # Yalnız sözlü atlamalar ayrıca anlatılmaz: anlatımı sozlu.json'da zaten var (ikinci harness çağrısı olmasın)
    sk = sorted(((s["start"], s["end"], s.get("categories", [])) for s in scenes if s.get("action") == "skip"
                 and s.get("categories") != ["sozlu"]))
    out: list[dict] = []
    for a, b, c in sk:
        if out and a - out[-1]["son"] <= BIRLESTIR_SN:
            o = out[-1]
            o["son"] = max(o["son"], b)
            o["n_atlama"] += 1
            o["kategoriler"] |= set(c)
        else:
            out.append({"bas": a, "son": b, "n_atlama": 1, "kategoriler": set(c)})
    return [{**o, "kategoriler": sorted(o["kategoriler"]), "bas": round(o["bas"], 3), "son": round(o["son"], 3)}
            for o in out if o["son"] - o["bas"] >= MIN_OLAY_SN]


def _srt_t(s: str) -> float:
    h, m, rest = s.strip().replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(rest)


def altyazi(src: str) -> list[tuple[float, float, str]]:
    """Kaynağın ilk metin altyazısı (gömülü akış ya da yan dosya) → [(bas, son, metin)]. Yoksa []."""
    from .softsub import sources
    for kaynak, _dil in sources(src):
        if kaynak.startswith("resim:"):
            continue
        try:
            if kaynak.startswith("akış:"):
                txt = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-map", f"0:s:{kaynak[5:]}", "-f", "srt", "-"],
                                     capture_output=True, text=True, check=True).stdout
            else:
                p = Path(kaynak)
                if p.suffix.lower() != ".srt":
                    txt = subprocess.run(["ffmpeg", "-v", "error", "-i", kaynak, "-f", "srt", "-"],
                                         capture_output=True, text=True, check=True).stdout
                else:
                    txt = p.read_text(errors="replace")
        except (subprocess.CalledProcessError, OSError):
            continue
        satir = []
        for blok in re.split(r"\n\s*\n", txt.replace("\r", "").strip()):
            ls = blok.split("\n")
            k = next((i for i, l in enumerate(ls) if "-->" in l), None)
            if k is None:
                continue
            a_, b_ = ls[k].split("-->")
            metin = re.sub(r"<[^>]+>|\{[^}]+\}", "", " ".join(ls[k + 1:])).strip()
            if metin:
                satir.append((_srt_t(a_), _srt_t(b_.split()[0]), metin))
        if satir:
            return satir
    return []


ASR_MODEL = "large-v3-turbo"
UZUN_PARCA_SN = 20.0   # bundan uzun tek ASR parçası takılma sayılır, yeniden dökülür


def konusma(work: str | Path, src: str | None = None) -> list[tuple[float, float, str]]:
    """Altyazı yoksa yerel ASR (faster-whisper, CPU int8; ctranslate2 CUDA 12 istiyor, sistem CUDA 13). Sonuç
    WORK/asr.json önbelleğinde. Ses ffmpeg ile çözülür (projedeki av sürümü faster-whisper'la uyumsuz)."""
    work = Path(work)
    on = work / "asr.json"
    if on.exists():
        return [tuple(x) for x in json.loads(on.read_text())["satir"]]
    import numpy as np
    from faster_whisper import WhisperModel
    src = src or json.loads((work / "analysis.json").read_text())["source"]
    au = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                      capture_output=True, check=True).stdout, np.float32)
    kok = Path(__file__).resolve().parent.parent / "models" / "whisper"
    m = WhisperModel(ASR_MODEL, device="cpu", compute_type="int8", cpu_threads=8, download_root=str(kok))
    segs, info = m.transcribe(au, vad_filter=True, beam_size=5)
    # Uydurma bastırma: müzik/sessizlikte düşük olasılıklı satırlar atılır (ARASTIRMA.md risk tablosu)
    satir = [(round(x.start, 2), round(x.end, 2), x.text.strip()) for x in segs
             if x.avg_logprob > -1.0 and x.no_speech_prob < 0.6 and x.text.strip()]
    # Takılma: Whisper bazen tek parçayı onlarca saniyeye yayıp gerisini düşürüyor (Asteroid City 73-178 sn tek satır,
    # Blast 9-51 sn). Uzun parça VAD'siz ve önceki metne koşulsuz yeniden dökülür.
    duz = []
    for a_, b_, m_ in satir:
        if b_ - a_ <= UZUN_PARCA_SN:
            duz.append((a_, b_, m_))
            continue
        s0, s1 = int(a_ * 16000), int(b_ * 16000)
        yeni, _ = m.transcribe(au[s0:s1], vad_filter=False, beam_size=5, condition_on_previous_text=False,
                               language=info.language)
        yeni = [(round(a_ + x.start, 2), round(a_ + x.end, 2), x.text.strip()) for x in yeni
                if x.avg_logprob > -1.0 and x.no_speech_prob < 0.6 and x.text.strip()]
        duz += yeni if len(yeni) > 1 else [(a_, b_, m_)]
    satir = duz
    on.write_text(json.dumps({"model": ASR_MODEL, "dil": info.language, "satir": satir}, ensure_ascii=False))
    return satir


def _izlenen(t: float, skips: list[tuple[float, float]]) -> bool:
    return not any(a - 0.05 <= t <= b + 0.05 for a, b in skips)


def hazirla(work: str | Path, level: str = "kadin", ofset: float = 0.0) -> list[Path]:
    """WORK/decision_<level>.json → WORK/anlatim/olay_NNN/istek.json. ofset: klip filmin ortasından kesilmişse
    (korpus klip_*/offset.json) altyazı zamanlarını film saatine çevirmek için. Var olan cevap.json'a dokunulmaz."""
    work = Path(work)
    an = json.loads((work / "analysis.json").read_text())
    dec = json.loads((work / f"decision_{level}.json").read_text())
    fps, sure = an["fps"], len(an["frames"]) / an["fps"]
    skips = sorted((s["start"], s["end"]) for s in dec["scenes"] if s.get("action") == "skip")
    sub = altyazi(an["source"]) or konusma(work, an["source"])
    kok = work / "anlatim"
    kok.mkdir(exist_ok=True)
    yazilan = []
    for n, o in enumerate(olaylar(dec["scenes"], fps), 1):
        d = kok / f"olay_{n:03d}"
        d.mkdir(exist_ok=True)

        def pencere(a: float, b: float) -> list[dict]:
            return [{"bas": round(x, 2), "son": round(y, 2), "metin": m} for x, y, m in sub if y > a and x < b]
        # Bağlam kareleri: kenardan KARE_PAY uzakta, izlenen (atlanmayan) zamanlar; en fazla 2+2
        once = [t for t in (o["bas"] - KARE_PAY, o["bas"] - KARE_PAY - 3) if t >= 0 and _izlenen(t, skips)]
        sonra = [t for t in (o["son"] + KARE_PAY, o["son"] + KARE_PAY + 3) if t < sure and _izlenen(t, skips)]
        istek = {
            "surum": 1,
            "olay": n,
            "bas": o["bas"], "son": o["son"], "sure": round(o["son"] - o["bas"], 2),
            "film_saati": [round(o["bas"] + ofset, 2), round(o["son"] + ofset, 2)],
            "n_atlama": o["n_atlama"], "kategoriler": o["kategoriler"],
            "altyazi": {"once": pencere(o["bas"] - BAGLAM_SN, o["bas"]), "sira": pencere(o["bas"], o["son"]),
                        "sonra": pencere(o["son"], o["son"] + BAGLAM_SN)},
            "kare_zamanlari": {"once": once, "sonra": sonra},   # kareler() karartılmış render'dan doldurur
            "kareler": [],
            "cevap_semasi": CEVAP_SEMA,
            "gorev": ("Bu bir filmdeki atlanan (izleyiciye gösterilmeyen) bir sahnedir. Öncesi/sonrası altyazı ve "
                      "karartılmış bağlam karelerinden yararlanarak izleyicinin hikâyeyi kaçırmaması için sahnede "
                      "olanı EN ÇOK 2 kısa, edepli Türkçe cümleyle anlat; yalnız olay örgüsü. Kurallar (edep jürisi 1 Ara): "
                      "(1) Beden, görünüş, giysi ya da cinsel birleşmenin nasıl olduğu anlatılmaz ('bedeniyle', 'üçlü', "
                      "'yakınlaşır' YOK); gerekiyorsa yalnız 'birlikte oldular / geceyi birlikte geçirdiler'. "
                      "(2) Birinin birini seyrettiği sahnede seyredilen kişi ve davranışı anlatılmaz ('kışkırtır', "
                      "'gösteriş yapar', 'bakakalır', 'izler' YOK); yalnız sonuç ('dikkatleri dağılır, şakalaşırlar'). "
                      "(3) Uygunsuz ayrıntıyı (soyunma, oyun, öpüşme) atla; sonraki sahneyi anlamak için gereken olguyu "
                      "söyle (ör. 'İkili geceyi birlikte geçirir; sabah Ali'nin gittiği anlaşılır.'). "
                      "(4) Doğruluk (doğruluk jürisi): YALNIZ bu istekteki konuşma dökümünü ve kareleri kanıt say; "
                      "dökümde geçmeyen isim, ilişki ya da olayı film bilginden EKLEME (isim yoksa 'kadın', 'adam' de). "
                      "Sonrası boşsa kapanış cümlesi uydurma. Komşu olayların içeriğini bu olaya taşıma. "
                      "(5) Fayda: metin EN ÇOK 150 karakter (birkaç saniyede okunmalı). 'onceki_anlatim' varsa aynı "
                      "sahnenin devamıdır: onu tekrarlama, yalnız YENİ bilgiyi yaz. Atlanan kısımda hikâyeye yeni bilgi "
                      "yoksa (yalnız yakınlaşma, tekrar) goster=false ver; o zaman ekranda yalnız 'Sahne atlandı' yazar. "
                      "Emin değilsen yeterli_bilgi=false. cevap.json'u cevap_semasi'na uygun yaz."),
        }
        (d / "istek.json").write_text(json.dumps(istek, ensure_ascii=False, indent=1))
        yazilan.append(d)
    return yazilan


def kareler(work: str | Path, level: str = "kadin", genislik: int = 640) -> int:
    """istek.json'lardaki bağlam kare zamanlarını KARARTILMIŞ render'dan çıkarır (tek GPU render çağrısı, --only ile
    yalnız o kareler; KS_ATLAMASIZ: kareler zaten izlenen zamanlardan). Ham kaynak kare yazılmaz. Döner: kare sayısı."""
    import os
    import tempfile
    work = Path(work)
    an = json.loads((work / "analysis.json").read_text())
    fps = an["fps"]
    isler = []      # (olay dizini, ad, kare no)
    for d in sorted((work / "anlatim").glob("olay_*")):
        i = json.loads((d / "istek.json").read_text())
        for yon in ("once", "sonra"):
            for k, t in enumerate(i["kare_zamanlari"][yon]):
                isler.append((d, f"{yon}_{k}.jpg", min(int(round(t * fps)), len(an["frames"]) - 1)))
    if not isler:
        return 0
    kare_no = sorted({f for _, _, f in isler})
    from .video import render_video
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "k.mp4"
        eski = os.environ.get("KS_ATLAMASIZ")
        os.environ["KS_ATLAMASIZ"] = "1"
        try:
            render_video(work, level, out, only=[(f, f) for f in kare_no], quiet=True)
        finally:
            if eski is None:
                os.environ.pop("KS_ATLAMASIZ", None)
            else:
                os.environ["KS_ATLAMASIZ"] = eski
        # Çıktı yalnız istenen kareleri sırayla içerir
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-vf", f"scale={genislik}:-2",
                        "-q:v", "3", str(Path(tmp) / "%05d.jpg")], check=True)
        cikan = sorted(Path(tmp).glob("*.jpg"))
        if len(cikan) != len(kare_no):
            raise RuntimeError(f"render {len(cikan)} kare verdi, {len(kare_no)} bekleniyordu")
        sira = {f: p for f, p in zip(kare_no, cikan)}
        for d, ad, f in isler:
            (d / ad).write_bytes(sira[f].read_bytes())
    for d in sorted((work / "anlatim").glob("olay_*")):
        i = json.loads((d / "istek.json").read_text())
        i["kareler"] = sorted(p.name for p in d.glob("once_*.jpg")) + sorted(p.name for p in d.glob("sonra_*.jpg"))
        (d / "istek.json").write_text(json.dumps(i, ensure_ascii=False, indent=1))
    return len(isler)


# ---------------------------------------------------------------- harness bağlayıcıları (headless)
ISTEM = ("Bu klasördeki istek.json dosyasını Read ile oku; 'kareler' listesindeki görselleri de Read ile aç (bunlar "
         "atlanan sahnenin ÖNCESİ ve SONRASINDAN, zaten karartılmış kareler). istek.json içindeki 'gorev'i yap. "
         "Yalnız cevap_semasi'na uyan JSON döndür.")


def _claude(d: Path, zaman: int) -> dict | None:
    r = subprocess.run(["claude", "-p", "--output-format", "json", "--json-schema", json.dumps(CEVAP_SEMA),
                        "--tools", "Read", "--allowedTools", "Read", "--strict-mcp-config", "--no-session-persistence",
                        "--max-turns", "6"], input=ISTEM, capture_output=True, text=True, cwd=d, timeout=zaman)
    try:
        return json.loads(r.stdout).get("structured_output")
    except json.JSONDecodeError:
        return None


def _opencode(d: Path, zaman: int) -> dict | None:
    i = json.loads((d / "istek.json").read_text())
    arg = ["opencode", "run", "--format", "json", "-f", "istek.json"]
    for k in i.get("kareler", []):
        arg += ["-f", k]
    r = subprocess.run(arg + [ISTEM + " Şema: " + json.dumps(CEVAP_SEMA)], capture_output=True, text=True, cwd=d,
                       timeout=zaman)
    metin = ""
    for l in r.stdout.splitlines():
        try:
            p = json.loads(l).get("part") or {}
        except json.JSONDecodeError:
            continue
        if p.get("type") == "text":
            metin += p.get("text", "")
    m = re.search(r"\{.*\}", metin, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None


HARNESS = {"claude": _claude, "opencode": _opencode}


def _gecerli(c) -> bool:
    return (isinstance(c, dict) and isinstance(c.get("metin"), str) and len(c["metin"]) <= 200
            and isinstance(c.get("guven"), (int, float)))


ONCEKI_SN = 60.0   # önceki olayın bitişinden bu kadar sonra başlayan olay aynı sahnenin devamı sayılır


def calistir(work: str | Path, harness: str = "claude", zaman: int = 300, yeniden: bool = False) -> dict:
    """Kuyruktaki her olay için kullanıcının harness'ini headless çağırır → olay_NNN/cevap.json. Ret/boş/şemasız
    cevapta cevap.json yazılmaz (render o olayı anlatımsız atlar). Döner: {olay: durum}."""
    work = Path(work)
    sonuc = {}
    onceki = None
    for d in sorted((work / "anlatim").glob("olay_*")):
        # Aynı sahnenin ardışık parçası: önceki özet isteğe eklenir, yalnız yeni bilgi yazılsın (fayda jürisi 1 Ara)
        i_ = json.loads((d / "istek.json").read_text())
        if onceki is not None and i_["bas"] - onceki[0] <= ONCEKI_SN:
            i_["onceki_anlatim"] = onceki[1]
        else:
            i_.pop("onceki_anlatim", None)
        (d / "istek.json").write_text(json.dumps(i_, ensure_ascii=False, indent=1))
        if (d / "cevap.json").exists():
            c_ = json.loads((d / "cevap.json").read_text())
            onceki = (i_["son"], c_["metin"]) if not yeniden else onceki
        if (d / "cevap.json").exists() and not yeniden:
            sonuc[d.name] = "var"
            continue
        try:
            c = HARNESS[harness](d, zaman)
        except subprocess.TimeoutExpired:
            c = None
        if _gecerli(c) and not c.get("reddedildi") and c.get("yeterli_bilgi", True):
            c["harness"] = harness
            (d / "cevap.json").write_text(json.dumps(c, ensure_ascii=False, indent=1))
            sonuc[d.name] = "yazildi"
            if c.get("goster", True):
                onceki = (i_["son"], c["metin"])
        else:
            sonuc[d.name] = "cevapsiz"
            (d / "cevap.json").unlink(missing_ok=True)   # yeniden koşuda eski cevap kalmasın
    return sonuc


# ---------------------------------------------------------------- render: atlamanın yerine yazı kartı
# Kullanıcı 30 Kas 23:25: ses yok, yalnız ekranda yazı. Kart atlanan aralığın İLK saniyelerini kaplar (görüntü kart,
# ses kısık), aralığın kalanı atlanır: görüntü/ses/altyazı zaman ekseni değişmeden eşit kalır.
KART_TABAN, KART_HIZ, KART_PAY = 3.0, 17.0, 1.0      # sn, karakter/sn, sn (fayda jürisi 1 Ara: 6-10 sn)
KART_FONT = "/usr/share/fonts/noto/NotoSans-Regular.ttf"


def kart_suresi(metin: str) -> float:
    return KART_TABAN + len(metin) / KART_HIZ + KART_PAY


def kartlar(work: str | Path) -> list[tuple[float, float, str]]:
    """Gösterilecek kartlar [(bas, son, metin)] — goster=false ya da cevapsız olay kartsız atlanır (eskisi gibi)."""
    out = []
    for d in sorted((Path(work) / "anlatim").glob("olay_*")):
        c = d / "cevap.json"
        if not c.exists():
            continue
        c = json.loads(c.read_text())
        if not c.get("goster", True) or not c.get("metin"):
            continue
        i = json.loads((d / "istek.json").read_text())
        out.append((i["bas"], min(i["son"], i["bas"] + kart_suresi(c["metin"])), c["metin"]))
    # Sözlü atlamaların kartı sozlu.json "anlatim" alanından (KS_SOZLU açıksa); görsel olay kartıyla çakışan eklenmez
    from . import video as _v
    if _v.SOZLU:
        from . import sozlu as _s
        for a, b, m in _s.atlanacak(work, hafif=_v.SOZLU_HAFIF):
            if m and not any(x[0] - 1 <= a <= x[1] + 1 or a - 1 <= x[0] <= b + 1 for x in out):
                out.append((a, min(b, a + kart_suresi(m)), m))
    return sorted(out)


def kart_gorsel(kare, metin: str):
    """Son izlenen kare: yoğun bulanık + karartılmış zemin, ortada sarılmış metin (Türkçe harfler için PIL)."""
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    h, w = kare.shape[:2]
    z = cv2.GaussianBlur(cv2.resize(kare, (max(1, w // 16), max(1, h // 16))), (0, 0), 2)
    z = (cv2.resize(z, (w, h), interpolation=cv2.INTER_LINEAR) * 0.35).astype(np.uint8)
    im = Image.fromarray(cv2.cvtColor(z, cv2.COLOR_BGR2RGB)); dr = ImageDraw.Draw(im)
    fs = max(20, h // 17); f = ImageFont.truetype(KART_FONT, fs); fk = ImageFont.truetype(KART_FONT, int(fs * 0.7))
    satir, s = [], ""
    for k in metin.split():
        t = (s + " " + k).strip()
        if dr.textlength(t, font=f) > w * 0.72 and s:
            satir.append(s); s = k
        else:
            s = t
    satir.append(s)
    ust = "Atlanan sahnede:"
    y = h // 2 - (len(satir) * fs * 1.35 + fs) / 2
    dr.text(((w - dr.textlength(ust, font=fk)) / 2, y), ust, font=fk, fill=(170, 170, 170)); y += fs * 1.2
    for s in satir:
        dr.text(((w - dr.textlength(s, font=f)) / 2, y), s, font=f, fill=(240, 240, 240)); y += fs * 1.35
    return cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
