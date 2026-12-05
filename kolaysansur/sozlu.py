"""Sözlü içerik süzgeci (research/anlatim/ARASTIRMA.md §d). Görsel modeller giyinik diyalogdaki cinsel konuşmayı
göremiyor (Blast from the Past: 4 olay, 97 sn kaçan). Altyazı/ASR metni ~5 dk'lık örtüşen pencerelerle YALNIZ METİN
olarak harness'e gider (film adı yok, görüntü yok → ucuz), aralık + sınıf döner, WORK/sozlu.json önbelleğine yazılır
(aynı metin → aynı karar, yeniden çağrı yok).
Kullanıcı kuralı: saf_erotik → atla; hayal_ettiren (hikâyeye katkılı olsa da) → atla + anlatım; ima_hafif → bırak
(kati seviyede atlanabilir); temiz → dokunma.
  python -m kolaysansur.sozlu WORK [--harness claude] [--yeniden]"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

PENCERE_SN, ORTUSME_SN = 300.0, 60.0
MODEL = os.environ.get("KS_SOZLU_MODEL", "sonnet")     # metin sınıflaması: büyük model gerekmez, kotayı az yer
SINIFLAR = ["saf_erotik", "hayal_ettiren", "ima_hafif"]
ATLA = {"saf_erotik", "hayal_ettiren"}
SEMA = {"type": "object", "properties": {"araliklar": {"type": "array", "items": {"type": "object", "properties": {
    "ilk": {"type": "integer"}, "son": {"type": "integer"},
    "sinif": {"type": "string", "enum": SINIFLAR},
    "hikaye_katkisi": {"type": "number", "minimum": 0, "maximum": 1},
    "gerekce": {"type": "string", "maxLength": 140},
    "anlatim": {"type": "string", "maxLength": 200}},
    "required": ["ilk", "son", "sinif", "hikaye_katkisi", "gerekce", "anlatim"]}}}, "required": ["araliklar"]}
GOREV = """Aşağıda bir film/dizi kesitinin konuşma dökümü var (numaralı satırlar, [n] dakika:saniye metin). Muhafazakâr
bir izleyici için cinsel içerikli KONUŞMALARI bul. Görüntü yok, yalnız söz.
Sınıflar:
- saf_erotik: cinsel eylemi/organları/arzuyu açıkça ya da kaba biçimde anlatan, hikâyeye katkısı olmayan konuşma.
- hayal_ettiren: hikâyeye katkılı olsa bile dinleyeni cinsel sahneyi zihninde canlandırmaya iten ayrıntılı konuşma.
- ima_hafif: geçen bir cinsel ima, şaka, "birlikte olduk" düzeyinde ayrıntısız söz.
Temiz satırları LİSTELEME. Küfür tek başına cinsel içerik değildir. Romantik ama cinsel olmayan söz temizdir.
ilk/son: aralığın ilk ve son satır numarası (konuşma bütün kalsın, yarım cümle bırakma).
gerekce: neden bu sınıf (edepli, ayrıntı tekrarlamadan, ≤140 harf).
anlatim: bu konuşma atlanırsa izleyiciye ekranda gösterilecek tek cümle; hikâye bilgisini ver, cinsel ayrıntı
verme (≤150 harf, Türkçe). Dökümde olmayanı uydurma; isim yalnız dökümde geçiyorsa.
Hiç yoksa boş liste döndür."""


def metin(work: Path, src: str | None = None) -> list[tuple[float, float, str]]:
    from .anlatim import altyazi, konusma
    src = src or json.loads((work / "analysis.json").read_text())["source"]
    return altyazi(src) or konusma(work, src)


def pencereler(satir, sure: float) -> list[tuple[int, int]]:
    out, t = [], 0.0
    while t < max(sure, 1.0):
        ix = [i for i, (a, b, _) in enumerate(satir) if b >= t and a < t + PENCERE_SN]
        if ix:
            out.append((ix[0], ix[-1]))
        t += PENCERE_SN - ORTUSME_SN
    return list(dict.fromkeys(out))


def _claude(istem: str, zaman: int) -> dict | None:
    r = subprocess.run(["claude", "-p", "--model", MODEL, "--output-format", "json", "--json-schema", json.dumps(SEMA),
                        "--tools", "", "--strict-mcp-config", "--no-session-persistence", "--max-turns", "3"],
                       input=istem, capture_output=True, text=True, timeout=zaman)
    try:
        return json.loads(r.stdout).get("structured_output")
    except json.JSONDecodeError:
        return None


def calistir(work: str | Path, src: str | None = None, yeniden: bool = False, zaman: int = 300) -> dict:
    work = Path(work)
    satir = metin(work, src)
    anahtar = hashlib.sha1(json.dumps([satir, GOREV, MODEL], ensure_ascii=False).encode()).hexdigest()[:16]
    on = work / "sozlu.json"
    if on.exists() and not yeniden:
        eski = json.loads(on.read_text())
        if eski.get("anahtar") == anahtar:
            return eski
    sure = satir[-1][1] if satir else 0.0
    araliklar, cagri = [], 0
    for i0, i1 in pencereler(satir, sure):
        dokum = "\n".join(f"[{i}] {int(a // 60):02d}:{int(a % 60):02d} {m}" for i, (a, _b, m) in
                          enumerate(satir) if i0 <= i <= i1)
        c = _claude(GOREV + "\n\n" + dokum, zaman)
        cagri += 1
        for x in (c or {}).get("araliklar", []):
            ilk, son = max(i0, min(x["ilk"], x["son"])), min(i1, max(x["ilk"], x["son"]))
            araliklar.append({**x, "ilk": ilk, "son": son, "bas": satir[ilk][0], "bit": satir[son][1]})
    # örtüşen pencerelerden gelen kopyaları birleştir (aynı sınıf, kesişen satırlar)
    araliklar.sort(key=lambda x: (x["ilk"], x["son"]))
    tek = []
    for x in araliklar:
        if tek and x["sinif"] == tek[-1]["sinif"] and x["ilk"] <= tek[-1]["son"]:
            tek[-1]["son"] = max(tek[-1]["son"], x["son"]); tek[-1]["bit"] = max(tek[-1]["bit"], x["bit"])
        else:
            tek.append(x)
    sonuc = {"anahtar": anahtar, "model": MODEL, "satir_sayisi": len(satir), "cagri": cagri, "araliklar": tek}
    on.write_text(json.dumps(sonuc, ensure_ascii=False, indent=1))
    return sonuc


def atlanacak(work: str | Path, hafif: bool = False) -> list[tuple[float, float, str]]:
    on = Path(work) / "sozlu.json"
    if not on.exists():
        return []
    return [(x["bas"], x["bit"], x["anlatim"]) for x in json.loads(on.read_text())["araliklar"] if x["sinif"] in ATLA or (hafif and x["sinif"] == "ima_hafif")]


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("work")
    ap.add_argument("--src")
    ap.add_argument("--yeniden", action="store_true")
    x = ap.parse_args()
    s = calistir(x.work, x.src, x.yeniden)
    print(json.dumps({k: v for k, v in s.items() if k != "araliklar"}), file=sys.stderr)
    for a in s["araliklar"]:
        print(f'{a["bas"]:7.1f}-{a["bit"]:7.1f} {a["sinif"]:13s} k{a["hikaye_katkisi"]:.1f} {a["gerekce"]}')
