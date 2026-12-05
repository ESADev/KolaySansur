"""Yeni bir VLM sorusunu korpusta dener (çekim orta karesi, CPU llama-server), mevcut vlm.json'a dokunmaz.
  python tools/gercek_vlm_soru.py yatak [--neg 60]
Pozitif: dış listede (iyi hizalanmış) etiketi POZ desenine uyan olayın içindeki çekim; negatif: tüm olayların
±10 sn dışı (film başına --neg tane, rastgele). Çıktı out/gercek/vlm_soru/<ad>.json; sonuna AUC ve eşik tablosu.
"""
import argparse
import json
import random
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from kolaysansur.gercek import vlm  # noqa: E402
import kolaysansur.gercek.disref as DR  # noqa: E402
from gercek_vlm_deg import auc  # noqa: E402

KORPUS = Path.home() / "Videos/gercek/korpus"
KOR = ROOT / "research/gercek/korpus"
SORU = {
    "yatak": ("Are two people in bed together, or is a couple being physically intimate or having sex (even if "
              "covered by sheets or clothed)? Answer Yes or No."),
    # 2026-11-30: NudeNet karanlık/kısmi çıplaklıkta kör (karanlık karede AUC 0.59; Children of Men doğum 162 sn kaçan)
    "ciplak": ("Is any person in this image naked or nude, showing bare breasts, bare buttocks or genitals? "
               "Answer Yes or No."),
    # 2026-11-30: soyunma (Butch Cassidy 1444-1540 kombinezona soyunma kaçıyor; kullanıcı: soyunma/giyinme → atla)
    "soyunma": ("Is a woman undressing, taking off her clothes, or standing in her slip or underwear? Answer Yes or No."),
}
POZ = re.compile(r"in bed|sensual|simulated|rape|after sex|explicit|sex scene|and sex|^sex 2$|having sex|fooling", re.I)
POZLAR = {"ciplak": re.compile(r"nud|naked|topless|breast", re.I), "soyunma": re.compile(r"undress|strip|disrob|lingerie|underwear", re.I)}


def ornekler(neg_n, poz=POZ):
    rnd = random.Random(0)
    out = []
    for sp in sorted(KOR.glob("*/sonuc.json")):
        s = json.loads(sp.read_text())
        skp = [x for x in s["skp"].values() if x["fark"] >= DR.MIN_FARK]
        if not skp:
            continue
        ev = [(o["t"][0], o["t"][1], o["etiket"]) for x in skp for o in x["olaylar"]]
        film = []
        for k in sorted((KORPUS / s["slug"]).glob("klip_*")):
            if not (k / "analysis.json").exists():
                continue
            a0 = json.loads((k / "offset.json").read_text())["a"]
            an = json.loads((k / "analysis.json").read_text())
            fps = an["fps"]
            for i, (b, e) in enumerate(an["shots"]):
                if e + 1 - b < vlm.MIN_KARE:
                    continue
                t = (b + e) / 2 / fps + a0
                ic = [et for x, y, et in ev if x <= t <= y]
                if any(poz.search(et) for et in ic):
                    film.append((1, k, i, t, (b + e) / 2 / fps, ic[0]))
                elif not any(x - 10 <= t <= y + 10 for x, y, _ in ev):
                    film.append((0, k, i, t, (b + e) / 2 / fps, ""))
        pos = [f for f in film if f[0]]
        neg = [f for f in film if not f[0]]
        out += pos + rnd.sample(neg, min(neg_n, len(neg)))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ad")
    ap.add_argument("--neg", type=int, default=60)
    ap.add_argument("--gpu", action="store_true")
    x = ap.parse_args()
    od = ROOT / "out/gercek/vlm_soru"
    od.mkdir(parents=True, exist_ok=True)
    op = od / f"{x.ad}.json"
    res = json.loads(op.read_text()) if op.exists() else {}
    ors = ornekler(x.neg, POZLAR.get(x.ad, POZ))
    print(f"{len(ors)} örnek, poz {sum(o[0] for o in ors)}", flush=True)
    with open(od / f"{x.ad}.log", "a") as log:
        pr, url = vlm._sunucu(x.gpu, log)
        try:
            for n, (y, k, i, t, tl, et) in enumerate(ors):
                key = f"{k.parent.name}/{k.name}/{i}"
                if key in res:
                    continue
                src = json.loads((k / "analysis.json").read_text())["source"]
                j = vlm._kare(src, tl)
                if not j:
                    continue
                res[key] = {"y": y, "t": round(t, 1), "et": et, "p": round(vlm.p_yes(url, j, SORU[x.ad]), 4)}
                if n % 20 == 0:
                    op.write_text(json.dumps(res))
                    print(n, flush=True)
            op.write_text(json.dumps(res))
        finally:
            pr.terminate()
            pr.wait(20)
    p = [r["p"] for r in res.values() if r["y"]]
    q = [r["p"] for r in res.values() if not r["y"]]
    print(f"AUC {auc(p, q):.3f}  poz {len(p)} neg {len(q)}")
    for th in (0.3, 0.5, 0.7, 0.9):
        print(f"  ≥{th}: poz {np.mean(np.array(p) >= th):.2f}  neg {np.mean(np.array(q) >= th):.3f}")
    print("en yüksek negatifler:", sorted(((r["p"], k) for k, r in res.items() if not r["y"]), reverse=True)[:8])


if __name__ == "__main__":
    main()
