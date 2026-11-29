"""Dış referans: insan yapımı atlama listeleri (VideoSkip Exchange .skp) → atlama aralıkları.

.skp biçimi: `HH:MM:SS.ss --> HH:MM:SS.ss` satırı, altında `kategori eylem seviye (not)`; son satır `{"servis": ofset}`.
Listeler akış servisinin süresine göre yazılmış (GoT HBO Max sürümü önizleme yüzünden ~1 dk kayık), bu yüzden
bizim dosyaya göre kayma bilinmez. Kayma, listenin cinsellik/çıplaklık aralıklarının tarama sinyaline (tara.npz:
NudeNet açık bölge ∨ Freepik orta+yüksek, saniyelik maks) en çok oturduğu ofset ile bulunur: 4 listede de el ile
bulunan ofsete ±1 sn (GoT 5791 +2, GoT 384 −64, Boys 4998 0, HotD 381 −2; research/gercek/ciplaklik-gece.md).

Yerleşim: WORK/disref/*.skp ya da kaynak videonun yanında <video>.skp.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np

# VideoSkip eklentisi (content2.js): kategori, etiketin PARANTEZ DIŞI kısmındaki köke göre: sex/nud = cinsellik-çıplaklık.
# Parantez içi not ("profane word 1 (sex)") kategori değildir. Öpüşme VideoSkip'te sex seviye 1.
KAT = re.compile(r"\b(sex|nud|kiss)", re.I)
NOT = re.compile(r"\([^)]*\)")
# Bizim sınırda atlanmayan liste olayları (SINIRLAR.md: gömleksiz erkek atlanmaz). Princess Bride listesinde 6 "shirtless
# man on stretcher" olayı vardı; dış ref katmanı bunları atlatıyordu (2026-11-27).
HARIC = re.compile(r"shirtless|bare[- ]?chest|topless (?:man|male|men|boy|guy)|male (?:chest|torso)|men's chest"
                   # Sözlü içerik (görsel atlama kapsamı dışı; Avengers Endgame "sex 1 (swearing)" 38 sn): küfür,
                   # "Sex 2 (talk)", sex word/audio, sexual dialogue, şaka/ima. "naked people talking" görsel, kalır.
                   r"|\b(?:swearing|profanity|cursing)\b|\((?:talk|sex joke|innuendo)\)|\bsex (?:word|audio)\b"
                   r"|\bsexual dialogue\b", re.I)
ARALIK = re.compile(r"\s*(-?[\d:.]+)\s*-->\s*(-?[\d:.]+)")
EXPOSED = ["FEMALE_BREAST_EXPOSED", "BUTTOCKS_EXPOSED", "FEMALE_GENITALIA_EXPOSED", "MALE_GENITALIA_EXPOSED",
           "ANUS_EXPOSED"]
ARAMA = 150          # ± sn ofset arama
PAD = 1.0            # el girişi sınırlar ±1-2 sn: her iki uca
MIN_FARK = 0.05
# Çıplaklık içeren olay satırı: yalnız bunlar tara sinyalinde tepe yapar. Hiç yoksa (BTTF "sex 1" listesi: röntgen,
# uyluk tutma) hizalama gürültüye oturuyor (BTTF +57/+58 sn, doğrusu 0; kare kontrolü 2026-11-30) → ofset 0.
SINYALLI = re.compile(r"nud|naked|topless|breast|sex [23]|sex blur|sex blank", re.I)      # içerideki ortalama sinyal − dışarıdaki: altındaysa hizalama güvenilmez


def _sn(x: str) -> float:
    neg = x.startswith("-")
    v = sum(float(p) * 60 ** k for k, p in enumerate(reversed(x.lstrip("-").split(":"))))
    return -v if neg else v


def oku(p: str | Path, haric: bool = True) -> list[list]:
    """[[başlangıç sn, bitiş sn, etiket satırı]] — yalnız cinsellik/çıplaklık/öpüşme kategorisi."""
    s = Path(p).read_text(errors="ignore").splitlines()
    out = []
    for i, l in enumerate(s):
        m = ARALIK.match(l)
        if m and i + 1 < len(s) and KAT.search(NOT.sub("", s[i + 1])) and not (haric and HARIC.search(s[i + 1])):
            a, b = _sn(m.group(1)), _sn(m.group(2))
            if b > a >= 0:
                out.append([a, b, s[i + 1].strip()])
    return out


VLM_HIZALA = True


def sinyal(tara: str | Path) -> np.ndarray:
    """Saniye başına maks çıplaklık sinyali."""
    z = np.load(tara)
    t = z["frame"] / float(z["fps"])
    cls = list(z["nn_classes"])
    nn = z["nn_conf"][:, [cls.index(c) for c in EXPOSED]].astype(np.float32).max(1)
    fp = z["freepik"].astype(np.float32)
    s = np.maximum(nn, fp[:, 2] + fp[:, 3])
    v = np.zeros(int(t.max()) + 2, np.float32)
    np.maximum.at(v, t.astype(int), s)
    if VLM_HIZALA:
        # VLM öpüşme puanı da hizalama sinyali (çekim boyunca): çıplaklığı olmayan listelerde (Flash Gordon: immodesty
        # + kissing) yalnız çıplaklıkla ofset tutmuyordu (fark 0.058), VLM öpüşmeleri listeden 6-38 sn önce buldu.
        w = Path(tara).parent
        if (w / "vlm.json").exists() and (w / "analysis.json").exists():
            an = json.loads((w / "analysis.json").read_text())
            fps = float(an["fps"])
            for k, r in json.loads((w / "vlm.json").read_text()).items():
                if not k.isdigit() or int(k) >= len(an["shots"]):
                    continue
                a, b = an["shots"][int(k)]
                i, j = int(a / fps), min(int(b / fps) + 1, len(v))
                if j > i:
                    v[i:j] = np.maximum(v[i:j], float(r.get("opus", 0.0)))
    return v


BELIRGIN = 0.02     # iç tepenin iki yanındaki çukura göre en az yüksekliği (gürültü tümseği değil)


def ic_tepe(egri: dict[int, float]) -> tuple[int, float]:
    """Ofset → fark eğrisinden en iyi İÇ tepe. Arama sınırındaki tepe yapaydır (eğri sınıra doğru tekdüze artar:
    Being There, Black Bag −70, 2026-11-28); iç tepe yoksa (0, 0.0) → çağıran zayıf sayar."""
    if not egri:
        return 0, 0.0
    ks = sorted(egri)
    lo, hi = ks[0], ks[-1]
    def belirgin(o):
        # her iki yönde, daha yüksek bir noktaya (ya da sınıra) varana dek inilen en derin çukur
        dus = []
        for yon in (-1, 1):
            k, mn = o + yon, egri[o]
            while lo <= k <= hi and egri.get(k, -9) <= egri[o]:
                mn = min(mn, egri.get(k, mn))
                k += yon
            dus.append(egri[o] - mn)
        return min(dus)

    ic = [o for o in ks[1:-1] if egri[o] >= egri.get(o - 1, -9) and egri[o] >= egri.get(o + 1, -9)
          and min(o - lo, hi - o) > 5 and belirgin(o) >= BELIRGIN]
    if not ic:
        return 0, 0.0
    o = max(ic, key=lambda k: egri[k])
    return o, egri[o]


def hizala(ref: list, v: np.ndarray, arama: int = ARAMA) -> tuple[int, float]:
    """(ofset, fark): fark = aralık içi ortalama sinyal − dışı."""
    egri = {}
    for o in range(-arama, arama + 1):
        m = np.zeros(len(v), bool)
        for a, b, _ in ref:
            m[max(int(a + o), 0):max(min(int(b + o), len(v)), 0)] = True
        if m.any() and (~m).any():
            egri[o] = float(v[m].mean() - v[~m].mean())
    return ic_tepe(egri)


def dosyalar(work: Path, src: str | None) -> list[Path]:
    fs = sorted((work / "disref").glob("*.skp")) if (work / "disref").is_dir() else []
    if src:
        p = Path(src).with_suffix(".skp")
        if p.exists():
            fs.append(p)
    return fs


def araliklar(work: str | Path, src: str | None = None) -> tuple[list, list]:
    """→ (aralıklar [[a, b, etiket]] sn, bizim dosyaya kaydırılmış ve PAD'li; bilgi satırları)."""
    work = Path(work)
    fs = dosyalar(work, src)
    if not fs and src:
        fs = bul(src)             # yerel liste yoksa VideoSkip kataloğundan (research/gercek/disref)
    import hashlib
    gor, tek = set(), []
    for f in fs:                  # aynı içerikli yeniden yüklemeler (GoT 5889 = 384) bir kez
        h = hashlib.sha1(f.read_bytes()).hexdigest()
        if h not in gor:
            gor.add(h)
            tek.append(f)
    fs = tek
    if not fs:
        return [], []
    tp = work / "tara.npz"
    v = sinyal(tp) if tp.exists() else None
    out, bilgi = [], []
    for f in fs:
        tum = oku(f, haric=False)   # hizalama tüm satırlarla: HARIC satırları (gömleksiz erkek) güçlü çıplaklık çapası
        ref = oku(f)
        if not ref:
            continue
        if v is None:
            o, fark = 0, float("nan")
            bilgi.append(f"{f.name}: tara.npz yok, ofset 0 varsayıldı")
        elif not any(SINYALLI.search(k) for _, _, k in ref):
            o, fark = 0, MIN_FARK
            bilgi.append(f"{f.name}: çıplaklık olayı yok, ofset 0")
        else:
            o, fark = hizala(tum, v)
        # Zayıf hizalamada (After the Hunt fark 0.006, tek olay: ofset −28 rastgele) ofset 0 ile bulunanı birlikte
        # kapsa: kaçan fazladan kötü. Güçlü hizalamalarda gerçek ofsetler −25..+3 sn, 0 iyi bir öncül.
        lo, hi = (min(0, o), max(0, o)) if fark < MIN_FARK else (o, o)
        if fark < MIN_FARK:
            print(f"UYARI: {f.name} hizalaması zayıf (fark {fark:.3f}); ofset 0 ile {o:+d} arası kapsanıyor",
                  file=sys.stderr)
        bilgi.append(f"{f.name}: {len(ref)} aralık, ofset {o:+d} sn, fark {fark:.3f}"
                     + (" (zayıf: 0 ile birleşik)" if lo != hi else ""))
        out += [[max(0.0, a + lo - PAD), b + hi + PAD, f"{f.stem}:{k}"] for a, b, k in ref]
    return out, bilgi


KATALOG = Path(__file__).resolve().parents[2] / "research" / "gercek" / "disref"
_SE = re.compile(r"[Ss](\d{1,2})[ ._-]*[Ee](\d{1,3})")


def _norm(t: str) -> str:
    t = re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()
    return re.sub(r"^the ", "", t)


def bul(src: str | Path, katalog: Path = KATALOG) -> list[Path]:
    """Video dosya adından (Dizi.Adi.S01E02...) katalogdaki bölümün .skp dosyaları. Filmler: adın yıldan önceki
    kısmı başlıkla birebir. Yanlış yüklenmiş dosya (dosya adında başka SxEy: GoT S1E1 sayfasında gots1e2) elenir."""
    kp = katalog / "katalog.json"
    if not kp.exists():
        return []
    import json
    ad = Path(src).stem
    m = _SE.search(ad)
    vids = json.loads(kp.read_text())["videolar"]
    vids = vids.values() if isinstance(vids, dict) else vids
    if m:
        dizi, s, e = _norm(ad[:m.start()]), int(m.group(1)), int(m.group(2))
        aday = [v for v in vids if v.get("tur") == "dizi" and _norm(v.get("dizi", "")) == dizi
                and v.get("sezon") == s and v.get("bolum") == e]
    else:
        yil = re.search(r"(19|20)\d\d", ad)
        bas = _norm(ad[:yil.start()] if yil else ad)
        aday = [v for v in vids if v.get("tur") != "dizi" and _norm(re.sub(r"\(\d{4}\)", "", v.get("baslik", ""))) == bas]
    out = []
    for v in aday:
        for sk in v.get("skipler", []):
            dm = _SE.search(sk.get("dosya_adi", "").replace("_", " ")) or re.search(
                r"s(\d{1,2})e(\d{1,3})", sk.get("dosya_adi", "").lower())
            if m and dm and (int(dm.group(1)), int(dm.group(2))) != (s, e):
                continue
            p = katalog / "vs" / f"{sk['id']}.skp"
            if p.exists() and oku(p):
                out.append(p)
    return out
