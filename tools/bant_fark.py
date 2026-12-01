"""Avret bant kuralı değişikliğinin set kliplerine etkisi: iki ortam (eski/yeni) için Serit maskelerini pencere içinde
örnekleyip piksel farkını ölçer. Kullanım: python tools/bant_fark.py "KS_X=0 KS_Y=0" [adım]
Yalnız önbelleği (avret.json) güncel kliplerde çalışır; GPU kullanmaz."""
import importlib, json, os, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
import kolaysansur.gercek.avret as A
from kolaysansur.video import _Masks

eski_env = dict(x.split("=") for x in sys.argv[1].split())
adim = int(sys.argv[2]) if len(sys.argv) > 2 else 6
SET = json.loads((ROOT / "out/gercek/karartma/set.json").read_text())


def maskeler(W, an, vl, env, a, b):
    """Modül sabitleri at() sırasında okunur: maskeler, ortam hâlâ geçerliyken hesaplanmalı (reload tüm Serit'leri etkiler)."""
    for k, v in env.items():
        os.environ[k] = v
    importlib.reload(A)
    try:
        veri = A.oku(W)
        if not veri or not veri.get("kareler"):
            # Anahtar uyuşmazlığı (ör. ETEK sonrası "etek2") → oku boş döner, iki taraf da maskesiz, fark 0 YANILTICI
            print(f"#{CUR}  önbellek eski/yok — önce GPU'da avret.hazirla"); return None
        s = A.Serit(an, veri, _Masks(W), vl)
        out = {}
        for i in range(a, b):
            m = s.at(i)
            if (i - a) % adim == 0:
                out[i] = None if m is None else np.packbits(m)
        return out
    except Exception as ex:      # noqa: BLE001
        print("  hata", ex); return None
    finally:
        for k in env:
            os.environ.pop(k)
        importlib.reload(A)


for c in SET:
    W = Path.home() / "Videos/gercek/korpus" / c["film"] / c["klip"]
    if not (W / "analysis.json").exists():
        print(f"#{c['no']:>2} yok"); continue
    an = json.loads((W / "analysis.json").read_text()); f = an["fps"]
    vp = W / "vlm.json"; vl = json.loads(vp.read_text()) if vp.exists() else None
    a, b = int(c["t0"] * f), int(c["t1"] * f)
    CUR = f"{c['no']:>2} {c['film']}"
    e, y = maskeler(W, an, vl, eski_env, a, b), maskeler(W, an, vl, {}, a, b)
    if e is None or y is None:
        continue
    kare = []
    for i in e:
        me, my = e[i], y[i]
        if me is None and my is None:
            continue
        if me is None or my is None:
            d = int(np.unpackbits(me if me is not None else my).sum())
        else:
            d = int(np.unpackbits(me ^ my).sum())
        if d > 500:
            kare.append(round(i / f - c["t0"], 1))
    print(f"#{c['no']:>2} {c['film']:<28} farklı örnek {len(kare)}" + (f"  pencere sn {kare[:8]}" if kare else ""))
