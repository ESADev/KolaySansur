"""video.py bayrağı için A/B: 4 GT bölümünde (GoT/Boys tam, HotD/Spartacus klip) karar + ölçüm, dış ref KAPALI.
  python tools/gercek_ab.py BAYRAK değer1 değer2 ...     (değerler Python ifadesi: None, 0.5, True)
Eskiden scratchpad/ab.py idi (yeniden başlatmada silindi, 2026-11-27). JOY_MALE_SHOT o betikte True'ya zorlanıyordu;
artık zorlanmıyor (varsayılan False, kod kapalı), sayılar bu yüzden önceki loglardan küçük farklarla ayrışabilir.
"""
import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import kolaysansur.video as V  # noqa: E402
import kolaysansur.gercek.disref as DR  # noqa: E402
from gercek_atlama_olc import olc  # noqa: E402

DR.araliklar = lambda *a, **k: ([], [])
TAM = ["got_s01e01", "theboys_s01e01"]
KLIP = ["hotd_s01e01", "spartacus_s01e01"]


def karar(w: Path):
    a = json.loads((w / "analysis.json").read_text())
    c = w / "ccip.npy"
    with contextlib.redirect_stderr(io.StringIO()):
        d = V.decide(a, "kadin", np.load(c) if c.exists() else None, w)
    return [(x["start"], x["end"]) for x in d["scenes"] if x["action"] == "skip"]


def calis():
    for ad in TAM + KLIP:
        gt = json.loads((ROOT / "research/gercek/gt" / f"{ad}.json").read_text())
        w = ROOT / "out/gercek" / ad
        if ad in TAM:
            print("==", ad.split("_")[0])
            olc(karar(w), gt)
        else:
            sk, pen = [], []
            for k in sorted(w.glob("klip_*")):
                if not (k / "analysis.json").exists():
                    continue
                o = json.loads((k / "offset.json").read_text())
                sk += [(x + o["a"], y + o["a"]) for x, y in karar(k)]
                pen.append((o["a"], o["b"]))
            g = dict(gt)
            g["olaylar"] = [e for e in gt["olaylar"] if any(a <= e["t"][0] and e["t"][1] <= b for a, b in pen)]
            print("==", ad.split("_")[0], "(klip)")
            olc(sk, g)
        sys.stdout.flush()


if __name__ == "__main__":
    bayrak = sys.argv[1]
    for v in [eval(x) for x in sys.argv[2:]]:
        setattr(V, bayrak, v)
        print(f"######## {bayrak}={v!r}")
        calis()
