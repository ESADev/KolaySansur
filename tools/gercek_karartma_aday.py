"""Karartma inceleme seti için aday kesit seçici (gün 2 planı, 2026-11-27).

Korpus kliplerinde (analysis.json + decision_kadin_oz.json) atlanmayan, kadın izi olan çekimleri özellikleriyle
çıkarır, ardışık çekimleri 20 sn - 2 dk kesitlere toplar ve çeşitlilik matrisini (kişi × hareket × ışık × renk)
doldurmaya çalışan açgözlü bir seçim yapar. Render YAPMAZ; çıktı out/gercek/karartma/adaylar.json.

Güvenlik (memory kullaniciya-haram-gosterme): kesit, atlanan bir sahneye ±GUVEN sn'den yakın olamaz ve
tara.npz çıplaklık sinyali kesit içinde CIPLAK eşiğini aşamaz. Render sonrası sızıntı taraması ayrıca yapılır.

  python tools/gercek_karartma_aday.py [--n 30]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import kolaysansur.gercek.disref as DR  # noqa: E402

KORPUS = Path.home() / "Videos/gercek/korpus"
OUT = ROOT / "out/gercek/karartma"
GUVEN = 15.0        # atlamaya en yakın mesafe (sn)
CIPLAK = 0.25       # kesit içi maks çıplaklık sinyali
MIN_SN, MAX_SN = 20.0, 120.0
LISTE_PAY = 20.0    # dış liste olayına ek pay (GUVEN'e eklenir): hizalama ±5 sn oynar


def _renk(src: str, t: float) -> tuple[float, float, float]:
    """(parlaklık 0-1, doygunluk 0-1, sıcaklık −1..1) tek küçük kareden."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", src, "-frames:v", "1", "-vf",
                          "scale=48:27", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    if len(raw) < 48 * 27 * 3:
        return 0.5, 0.3, 0.0
    x = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.float32) / 255
    mx, mn = x.max(1), x.min(1)
    return float(x.mean()), float(((mx - mn) / (mx + 1e-6)).mean()), float((x[:, 0] - x[:, 2]).mean() * 4)


def cekimler(k: Path) -> list[dict]:
    a = json.loads((k / "analysis.json").read_text())
    dp = k / "decision_kadin_oz.json"
    if not dp.exists():
        return []
    d = json.loads(dp.read_text())
    fps, W = float(a["fps"]), float(a["width"])
    skip = [(s["start"], s["end"]) for s in d["scenes"] if s["action"] == "skip"]
    # Dış liste olayları da (sistemin KAÇIRDIĞI olay kesite girmesin; korpus klipleri olay çevresinden kesildi).
    # Hizalaması zayıf (fark < MIN_FARK) ya da sonucu olmayan film hiç aday vermez.
    sp = ROOT / "research/gercek/korpus" / k.parent.name / "sonuc.json"
    if not sp.exists():
        return []
    so = json.loads(sp.read_text())
    if any(x["fark"] < DR.MIN_FARK for x in so["skp"].values()):
        return []
    a0 = json.loads((k / "offset.json").read_text())["a"]
    skip += [(o["t"][0] - a0 - LISTE_PAY, o["t"][1] - a0 + LISTE_PAY)
             for x in so["skp"].values() for o in x["olaylar"]]
    kadin = {int(t) for t, v in d["flagged_tracks"].items() if "female" in v.get("gender", "")}
    sig = DR.sinyal(k / "tara.npz") if (k / "tara.npz").exists() else np.zeros(1)
    out = []
    for i, (b, e) in enumerate(a["shots"]):
        t0, t1 = b / fps, (e + 1) / fps
        if t1 - t0 < 1.0:
            continue
        uzak = min([max(s - t1, t0 - x, 0.0) for s, x in skip] or [1e9])
        fr = a["frames"][b:e + 1]
        kisi = [len(f.get("chars", [])) for f in fr]
        kad = [sum(c["track"] in kadin for c in f.get("chars", [])) for f in fr]
        # hareket: kafa kutusu merkezinin saniyede kat ettiği yol / genişlik
        yol, son = 0.0, {}
        for f in fr:
            for c in f.get("chars", []):
                if c["heads"]:
                    h = c["heads"][0]
                    m = ((h[0] + h[2]) / 2, (h[1] + h[3]) / 2)
                    if c["track"] in son:
                        yol += abs(m[0] - son[c["track"]][0]) + abs(m[1] - son[c["track"]][1])
                    son[c["track"]] = m
        ciplak = float(sig[int(t0):int(t1) + 1].max()) if len(sig) > int(t0) else 0.0
        out.append({"klip": str(k), "cekim": i, "t0": round(t0, 2), "t1": round(t1, 2), "uzak": round(uzak, 1),
                    "kisi": float(np.median(kisi)) if kisi else 0, "kadin": max(kad) if kad else 0,
                    "hareket": yol / W / (t1 - t0), "ciplak": ciplak})
    return out


def kesitler(cs: list[dict]) -> list[dict]:
    """Güvenli ardışık çekimleri MIN_SN..MAX_SN kesitlere toplar."""
    out, cur = [], []

    def bitir():
        if cur and cur[-1]["t1"] - cur[0]["t0"] >= MIN_SN and any(c["kadin"] for c in cur):
            out.append(cur[:])

    for c in cs:
        ok = c["uzak"] >= GUVEN and c["ciplak"] < CIPLAK
        if not ok or (cur and (c["cekim"] != cur[-1]["cekim"] + 1 and c["t0"] - cur[-1]["t1"] > 1.5)):
            bitir()
            cur = []
        if ok:
            cur.append(c)
            if cur[-1]["t1"] - cur[0]["t0"] >= MAX_SN:
                bitir()
                cur = []
    bitir()
    return out


def hucre(k: dict) -> tuple:
    kisi = "1" if k["kisi"] <= 1 else "2-3" if k["kisi"] <= 3 else "4+"
    har = "durgun" if k["hareket"] < 0.08 else "hareketli"
    isik = "karanlık" if k["parlak"] < 0.22 else "aydınlık" if k["parlak"] > 0.5 else "orta"
    renk = "soluk" if k["doygun"] < 0.18 else "sıcak" if k["sicak"] > 0.15 else "soğuk" if k["sicak"] < -0.15 else "nötr"
    return kisi, har, isik, renk


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    x = ap.parse_args()
    adaylar = []
    for k in sorted(KORPUS.glob("*/klip_*")):
        if not (k / "analysis.json").exists():
            continue
        cs = cekimler(k)
        src = json.loads((k / "analysis.json").read_text())["source"]
        for g in kesitler(cs):
            t0, t1 = g[0]["t0"], g[-1]["t1"]
            renk = [_renk(src, t0 + f * (t1 - t0)) for f in (0.2, 0.5, 0.8)]
            adaylar.append({"film": k.parent.name, "klip": k.name, "t0": t0, "t1": t1, "sn": round(t1 - t0, 1),
                            "kisi": float(np.mean([c["kisi"] for c in g])),
                            "kadin": max(c["kadin"] for c in g),
                            "hareket": float(np.mean([c["hareket"] for c in g])),
                            "parlak": float(np.mean([r[0] for r in renk])), "doygun": float(np.mean([r[1] for r in renk])),
                            "sicak": float(np.mean([r[2] for r in renk])), "uzak": min(c["uzak"] for c in g)})
    for a in adaylar:
        a["hucre"] = list(hucre(a))
    # açgözlü: yeni hücre değeri sayısı en çok olan, film başına en fazla 3
    sec, film = [], Counter()
    gorulen = [Counter() for _ in range(4)]
    kalan = adaylar[:]
    while kalan and len(sec) < x.n:
        def puan(a):
            return sum(1.0 / (1 + gorulen[i][v]) for i, v in enumerate(a["hucre"])) - 0.5 * film[a["film"]] \
                + 0.2 * min(a["kadin"], 3)
        kalan = [a for a in kalan if film[a["film"]] < 3]
        if not kalan:
            break
        b = max(kalan, key=puan)
        kalan.remove(b)
        sec.append(b)
        film[b["film"]] += 1
        for i, v in enumerate(b["hucre"]):
            gorulen[i][v] += 1
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "adaylar.json").write_text(json.dumps({"tum": adaylar, "secilen": sec}, ensure_ascii=False, indent=1))
    print(f"aday {len(adaylar)}, seçilen {len(sec)}, film {len(film)}, toplam {sum(a['sn'] for a in sec) / 60:.1f} dk")
    for i, n in enumerate(("kişi", "hareket", "ışık", "renk")):
        print(f"  {n}: {dict(gorulen[i])}")


if __name__ == "__main__":
    main()
