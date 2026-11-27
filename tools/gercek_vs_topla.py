"""VideoSkip Exchange atlama listelerini (.skp, düz metin) kibarca topla ve katalogla.
  python tools/gercek_vs_topla.py tara      → başlık/dizi/video sayfaları → research/gercek/disref/katalog.json
  python tools/gercek_vs_topla.py indir [--yalniz-dizi] [--sure DAKIKA]
                                           → .skp dosyaları research/gercek/disref/vs/<id>.skp (önce diziler)
  python tools/gercek_vs_topla.py ozet     → her dosyanın sex/nudity/profanity özeti katalog.json'a,
                                             aday listesi research/gercek/disref/aday_bolumler.md
Yeniden başlatılabilir: taranmış video ve indirilmiş dosya atlanır. İstekler arası ≥1.2 sn, tek bağlantı,
genel User-Agent. 429/5xx → üstel geri çekilme. Dosyalar yalnız metin olarak okunur, hiçbir şey çalıştırılmaz.
Seviye (VideoSkip rubric, sex): 1 = çocuk için sorunlu (öpüşme, cinsellik konuşması, sırttan/uzak çıplaklık),
2 = genç için (ima edilen seks, tutkulu öpüşme, önden çıplaklık), 3 = yetişkin için (açık seks...)."""
import html, json, re, sys, time, urllib.error, urllib.request
from collections import defaultdict
from pathlib import Path

B = "https://videoskip.herokuapp.com"
UA = "Mozilla/5.0 (X11; Linux x86_64) research-crawler"
KOK = Path(__file__).resolve().parent.parent / "research/gercek/disref"
KAT = KOK / "katalog.json"
VS = KOK / "vs"
BEKLE = 1.2
_son = [0.0]


def al(yol, ham=False):
    for den in range(6):
        g = _son[0] + BEKLE - time.time()
        if g > 0:
            time.sleep(g)
        _son[0] = time.time()
        try:
            r = urllib.request.urlopen(urllib.request.Request(B + yol, headers={"User-Agent": UA}), timeout=60)
            v = r.read()
            if ham:
                return v, r.headers.get("Content-Disposition", "")
            return v.decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return (None, "") if ham else None
            if e.code in (429,) or e.code >= 500:
                time.sleep(30 * 2 ** den)
                continue
            raise
        except (urllib.error.URLError, TimeoutError):
            time.sleep(15 * 2 ** den)
    raise RuntimeError(f"vazgeçildi: {yol}")


def yukle():
    return json.loads(KAT.read_text()) if KAT.exists() else {"basliklar": {}, "videolar": {}}


def kaydet(k):
    t = KAT.with_suffix(".tmp")
    t.write_text(json.dumps(k, ensure_ascii=False, indent=1))
    t.replace(KAT)


def temiz(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def video_sayfasi(vid):
    h = al(f"/exchange/videos/{vid}/")
    if h is None:
        return None
    h1 = re.search(r"<h1>(.*?)</h1>", h, re.S)
    d = {"baslik": temiz(h1.group(1)) if h1 else "", "skipler": []}
    m = re.search(r'<a href="/exchange/series/(\d+)/">(.*?)</a>\s*S(\d+)\s*E(\d+):?\s*(.*?)</h1>', h, re.S)
    if m:
        d.update(dizi_id=int(m.group(1)), dizi=temiz(m.group(2)), sezon=int(m.group(3)), bolum=int(m.group(4)),
                 bolum_adi=temiz(m.group(5)))
    for k in ("Content Rating", "Released"):
        r = re.search(rf"<li>{k}:\s*(.*?)</li>", h)
        if r:
            d[k.split()[0].lower()] = temiz(r.group(1))
    imdb = re.search(r"imdb\.com/title/(tt\d+)", h)
    if imdb:
        d["imdb"] = imdb.group(1)
    for td in re.findall(r'<a href="/exchange/skip/(\d+)/"><strong>Skip file</strong></a>(.*?)</td>', h, re.S):
        sid, rest = td
        u = re.search(r'/exchange/user/(\d+)/"><strong>(.*?)</strong>', rest)
        tarih = re.search(r"</strong>\s*on\s*([^<]+)", rest)
        f = re.search(r"Filters: </strong>(.*?)</p>", rest, re.S)
        dl = re.search(r"<em>(\d+) downloads", rest)
        d["skipler"].append({"id": int(sid), "yukleyici": temiz(u.group(2)) if u else "",
                             "yukleyici_id": int(u.group(1)) if u else None,
                             "tarih": tarih.group(1).strip() if tarih else "",
                             "filtre": temiz(f.group(1)) if f else "", "indirme": int(dl.group(1)) if dl else None})
    d["istek_var"] = "There are no pending skip file requests" not in h
    return d


def tara():
    k = yukle()
    if not k["basliklar"]:
        for harf in [chr(c) for c in range(65, 91)] + ["misc"]:
            h = al(f"/exchange/browsevideos/{harf}/")
            for tur, i, ad in re.findall(r'<a href="/exchange/(videos|series)/(\d+)/"><b>(.*?)</b></a>', h):
                k["basliklar"][f"{tur}/{i}"] = {"tur": "dizi" if tur == "series" else "film", "id": int(i),
                                                "ad": temiz(ad), "harf": harf}
            print(harf, len(k["basliklar"]), flush=True)
        kaydet(k)
    # dizi sayfaları → bölüm video id'leri
    for anahtar, b in k["basliklar"].items():
        if b["tur"] == "dizi" and "bolumler" not in b:
            h = al(f"/exchange/series/{b['id']}/") or ""
            b["bolumler"] = [int(v) for v in re.findall(r'<a href="/exchange/videos/(\d+)/">', h)]
            kaydet(k)
    sira = [(v, "dizi") for b in k["basliklar"].values() if b["tur"] == "dizi" for v in b["bolumler"]]
    sira += [(b["id"], "film") for b in k["basliklar"].values() if b["tur"] == "film"]
    print(f"{len(sira)} video sayfası ({sum(t == 'dizi' for _, t in sira)} bölüm)", flush=True)
    for n, (vid, tur) in enumerate(sira):
        if str(vid) in k["videolar"]:
            continue
        d = video_sayfasi(vid)
        if d is not None:
            d["tur"] = tur
            k["videolar"][str(vid)] = d
        if n % 25 == 0:
            kaydet(k)
            print(n, len(k["videolar"]), flush=True)
    kaydet(k)


def indir(yalniz_dizi=False, sure=None):
    k = yukle()
    VS.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    is_ = [(v, s) for tur in ("dizi", "film") for vid, v in k["videolar"].items() if v["tur"] == tur
           for s in v["skipler"]]
    if yalniz_dizi:
        is_ = [x for x in is_ if x[0]["tur"] == "dizi"]
    n = 0
    for v, s in is_:
        p = VS / f"{s['id']}.skp"
        if p.exists():
            continue
        if sure and time.time() - t0 > sure * 60:
            print("süre doldu", flush=True)
            break
        veri, cd = al(f"/exchange/skip/{s['id']}/download/", ham=True)
        if veri is None:
            s["yok"] = True
            continue
        p.write_bytes(veri[:2_000_000])
        m = re.search(r'filename="?([^";]+)', cd)
        s["dosya_adi"] = m.group(1) if m else ""
        n += 1
        if n % 25 == 0:
            kaydet(k)
            print(n, flush=True)
    kaydet(k)
    kalan = sum(not (VS / f"{s['id']}.skp").exists() and not s.get("yok") for _, s in is_)
    print(f"indirilen {n}, kalan {kalan}")


# ---------- ayrıştırma ----------
SAAT = re.compile(r"^\s*(-?[\d:.]+)\s*-->\s*(-?[\d:.]+)")


def sn(x):
    neg = x.startswith("-")
    t = sum(float(v or 0) * 60 ** i for i, v in enumerate(reversed(x.lstrip("-").split(":"))))
    return -t if neg else t


def ayir(metin):
    """VideoSkip mantığıyla: etiket = parantez dışı metin, kategori ilk eşleşen kök, seviye ilk rakam (yoksa 1)."""
    s = metin.splitlines()
    out, servis = [], {}
    for i, l in enumerate(s):
        m = SAAT.match(l)
        if not m:
            continue
        lab = s[i + 1].strip() if i + 1 < len(s) else ""
        if lab.startswith("//"):
            continue
        try:
            a, b = sn(m.group(1)), sn(m.group(2))
        except ValueError:
            continue
        if a < 0:  # ekran görüntüsü senkron işareti
            continue
        dis = re.sub(r"\(.*?\)", "", lab.lower())
        kat = ("sex" if re.search(r"sex|nud", dis) else "violence" if re.search(r"vio|gor", dis) else
               "profanity" if re.search(r"pro|cur|hat", dis) else "drugs" if re.search(r"alc|dru|smo", dis) else
               "scary" if re.search(r"fri|sca|int", dis) else "other" if re.search(r"oth|bor", dis) else None)
        sv = re.search(r"\d", dis)
        sv = min(int(sv.group()), 3) if sv else 1
        el = ("mute" if re.search(r"aud|sou", dis) else "blank" if re.search(r"vid|ima|img", dis) else
              "blur" if "blu" in dis else "fast" if "fas" in dis else "skip")
        out.append({"a": round(a, 2), "b": round(b, 2), "kat": kat, "sv": sv, "el": el, "etiket": lab[:120]})
    for l in reversed(s):
        l = l.strip()
        if l.startswith("{") and l.endswith("}"):
            try:
                servis = json.loads(l)
            except ValueError:
                pass
            break
    return out, servis


def ozet():
    k = yukle()
    for vid, v in k["videolar"].items():
        for s in v["skipler"]:
            p = VS / f"{s['id']}.skp"
            if not p.exists():
                continue
            iv, servis = ayir(p.read_text(errors="ignore"))
            sx = [x for x in iv if x["kat"] == "sex"]
            s["servis"] = servis
            s["ozet"] = {"aralik": len(iv), "sex_n": len(sx), "sex_sn": round(sum(max(x["b"] - x["a"], 0) for x in sx), 1),
                         "sex_sv": {str(n): sum(x["sv"] == n for x in sx) for n in (1, 2, 3)},
                         "sex_sv3_sn": round(sum(x["b"] - x["a"] for x in sx if x["sv"] == 3), 1),
                         "ciplak_n": sum(bool(re.search(r"nud|naked|nake|topless|breast|butt", x["etiket"].lower())) for x in sx),
                         "opusme_n": sum(bool(re.search(r"kiss", x["etiket"].lower())) for x in sx),
                         "profanity_n": sum(x["kat"] == "profanity" for x in iv),
                         "diger": {c: sum(x["kat"] == c for x in iv) for c in ("violence", "drugs", "scary", "other", None) if any(x["kat"] == c for x in iv)} if iv else {},
                         "son_sn": round(max((x["b"] for x in iv), default=0), 0)}
            s["ozet"]["diger"] = {str(a): b for a, b in s["ozet"]["diger"].items()}
    kaydet(k)
    aday(k)


def aday(k):
    hafif, yogun = [], []
    for vid, v in k["videolar"].items():
        ss = [s for s in v["skipler"] if "ozet" in s]
        if v["tur"] != "dizi" or not ss:
            continue
        sex = [s for s in ss if s["ozet"]["sex_n"] > 0]
        mx_sv3 = max(s["ozet"]["sex_sv3_sn"] for s in ss)
        mx_sn = max(s["ozet"]["sex_sn"] for s in ss)
        ciplak = max(s["ozet"]["ciplak_n"] for s in ss)
        imza = {}
        for s_ in ss:
            t = (VS / f"{s_['id']}.skp").read_text(errors="ignore")
            imza.setdefault(tuple((x["a"], x["b"]) for x in ayir(t)[0]), []).append(s_["id"])
        kopya = [v_ for v_ in imza.values() if len(v_) > 1]
        sat = {"kopya": kopya, "bagimsiz": len(imza), "vid": int(vid), "dizi": v.get("dizi", v["baslik"]), "sb": f"S{v.get('sezon', '?')}E{v.get('bolum', '?')}",
               "skip": [s["id"] for s in ss], "yuk": len({s["yukleyici"] for s in ss}),
               "n": [s["ozet"]["sex_n"] for s in ss], "sn": [s["ozet"]["sex_sn"] for s in ss],
               "sv": [s["ozet"]["sex_sv"] for s in ss], "prof": [s["ozet"]["profanity_n"] for s in ss],
               "adlar": [s.get("dosya_adi", "") for s in ss], "mx_sv3": mx_sv3, "mx_sn": mx_sn, "ciplak": ciplak}
        if mx_sv3 >= 20 or ciplak >= 3 or mx_sn >= 180:
            yogun.append(sat)
        elif sex and mx_sv3 <= 5 and mx_sn <= 90 and ciplak <= 1:
            hafif.append(sat)
    hafif.sort(key=lambda r: (-r["bagimsiz"], -(sum(r["prof"]) > 0), r["mx_sn"]))
    yogun.sort(key=lambda r: (r["dizi"], r["sb"]))

    def satir(r):
        sv = "; ".join("/".join(str(d[x]) for x in "123") for d in r["sv"])
        return (f"| {r['dizi']} | {r['sb']} | {', '.join(map(str, r['skip']))} | {r['yuk']} | "
                f"{', '.join(map(str, r['n']))} | {', '.join(map(str, r['sn']))} | {sv} | "
                f"{', '.join(map(str, r['prof']))} | {' '.join(a for a in r['adlar'] if a)[:60]} | "
                f"{'aynı aralıklar: ' + str(r['kopya']) if r['kopya'] else ''} |")
    bas = ("| Dizi | Bölüm | skip id | yükleyici | sex aralık | sex sn | sv 1/2/3 | küfür | dosya adı | not |\n"
           "|---|---|---|---|---|---|---|---|---|---|")
    vids = k["videolar"].values()
    md = ["# VideoSkip Exchange — dizi bölümü adayları", "",
          f"Kaynak: tools/gercek_vs_topla.py; katalog.json. {len(k['basliklar'])} başlık, {len(k['videolar'])} video, "
          f"{sum(len(v['skipler']) for v in vids)} skip dosyası.",
          "Sütunlar dosya başına (aynı sırada). sex = VideoSkip 'sex|nud' kategorisi. Seviye: 1 çocuk için sorunlu "
          "(öpüşme, konuşma, sırttan/uzak çıplaklık), 2 genç için (ima edilen seks, tutkulu öpüşme, önden çıplaklık), "
          "3 yetişkin için (açık seks). Dosya adı bölümü doğrulamak için (yanlış bölüme yükleme olabilir).", "",
          "## (a) Hafif — serbest test adayları", "",
          "Ölçüt: en az bir dosyada sex aralığı var; seviye-3 toplamı ≤ 5 sn, sex toplamı ≤ 90 sn, çıplaklık etiketi ≤ 1. "
          "Bağımsız (farklı aralıklı) dosya sayısı çok olanlar, sonra küfür aralığı olanlar (ofset hizalaması) üstte. "
          "Etiket notsuz 'sex 2' gibi dosyalarda içerik türü belirsizdir.", "", bas] + [satir(r) for r in hafif] + [
          "", "## (b) Yoğun — kullanıcı onayı olmadan İNDİRİLMEYECEK (yalnız liste)", "",
          "Ölçüt: seviye-3 ≥ 20 sn ya da çıplaklık etiketi ≥ 3 ya da sex toplamı ≥ 180 sn.", "", bas] + [satir(r) for r in yogun]
    (KOK / "aday_bolumler.md").write_text("\n".join(md) + "\n")
    print(f"hafif {len(hafif)}, yoğun {len(yogun)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "tara":
        tara()
    elif a[0] == "indir":
        indir("--yalniz-dizi" in a, float(a[a.index("--sure") + 1]) if "--sure" in a else None)
    elif a[0] == "ozet":
        ozet()
