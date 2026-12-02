"""Render çıktısı denetimi: Serit'in (render'ın kendi analiziyle) bant öngördüğü piksellerin render'da gerçekten
değişip değişmediği. Kaynak taraması render'ı temsil etmiyordu (1 Ara: kimlik bölmesi, BB çekim 751) → doğrudan çıktı.

Kullanım: python tools/render_fark_denetim.py WORK CIKTI.mkv [--only a-b,c-d] [esik=0.7]
--only render'daki ile aynı olmalı (çıktı kareleri kaynak aralıklarına sırayla eşlenir); yoksa tüm bölüm, atlanan
kareler (decision skip) çıktıda yok sayılır → bu modda yalnız --only ile güvenilir.
Çıktı: örtüsü eşikten düşük kareler, çekim bazında gruplanmış.
"""
import json, os, sys
from collections import defaultdict
from pathlib import Path
import cv2, numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kolaysansur.gercek import avret as A                     # noqa: E402
from kolaysansur.video import _Masks, render_analizi           # noqa: E402

w, cikti = Path(sys.argv[1]), sys.argv[2]
args = sys.argv[3:]
only = None
if "--only" in args:
    k = args.index("--only"); only = [tuple(map(int, p.split("-"))) for p in args[k + 1].split(",")]; del args[k:k + 2]
ALT = "--alt" in args
if ALT:
    args.remove("--alt")   # yalnız maske kutusunun alt %65'i: yakın planda bilerek açılan yüz/saç ölçümü düşürmesin
esik = float(args[0]) if args else 0.7
an, dec = render_analizi(w); f = an["fps"]
# Render'ın atladığı kareler çıktıda yok; anlatım kartı kareleri (KS_ANLATIM=1) çıktıda var ama kaynak değil
N = an["frames_total"]
skip = np.zeros(N, bool); kart = np.zeros(N, bool)
for sc in dec["scenes"]:
    if sc["action"] == "skip":
        skip[max(0, int(sc["start"] * f)):min(N, int(np.ceil(sc["end"] * f)))] = True
if os.environ.get("KS_ANLATIM") == "1":
    from kolaysansur import anlatim as _anl
    for ka, kb, _ in _anl.kartlar(w):
        a_, b_ = max(0, int(ka * f)), min(N, int(np.ceil(kb * f)))
        if b_ > a_ and skip[a_:b_].all():
            kart[a_:b_] = True; skip[a_:b_] = False
vl = json.loads((w / "vlm.json").read_text()) if (w / "vlm.json").exists() else {}
s = A.Serit(an, A.oku(w), _Masks(w), vl)
src = sorted({i for a, b in only for i in range(a, b + 1)}) if only else list(range(N))  # render çıktısı zaman sırasında (ters --only kayıyordu)
src = [i for i in src if not skip[i]]
o = cv2.VideoCapture(cikti); k_ = cv2.VideoCapture(an["source"]); k_.set(1, src[0]); prev = src[0] - 1
kotu = defaultdict(list); n_bant = 0
RESIM = os.environ.get("KS_DENETIM_RESIM"); en_kotu = {}
KAFA_DUS = os.environ.get("KS_DENETIM_KAFA", "1") == "1"
if RESIM:
    Path(RESIM).mkdir(parents=True, exist_ok=True)
for i in src:
    if i != prev + 1:
        k_.set(1, i)
    prev = i
    _, b = k_.read(); ok, a = o.read()
    if not ok:
        print("çıktı erken bitti, kaynak kare", i); break
    if kart[i]:
        continue
    m = s.at(i)
    if m is None or m.sum() < 200:
        continue
    n_bant += 1
    mm = cv2.resize(m.astype(np.uint8), (b.shape[1], b.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    if ALT:
        ys_ = np.where(mm.any(axis=1))[0]
        mm[:int(ys_.min() + 0.35 * (ys_.max() - ys_.min() + 1))] = False
    # Render erkek bandında kafayı/saçı açık bırakır (video.py BANT_KAFA); beklenen maske de kafa kutusunu düşsün, yoksa
    # yakın planda açık kafa "düşük örtü" sayılıyordu (BB 2488.8 gaz maskeli Walt, 2 Ara). Kutu %20 genişletilir.
    if KAFA_DUS:
        for c in an["frames"][an["frames"][i].get("dup", i)].get("chars", []):
            for x1, y1, x2, y2 in c.get("heads", []):
                pw, ph = 0.2 * (x2 - x1), 0.2 * (y2 - y1)
                mm[max(0, int(y1 - ph)):max(0, int(y2 + ph)), max(0, int(x1 - pw)):max(0, int(x2 + pw))] = False
    # Zaten karanlık piksel karartılınca fark çıkmaz (BB kokpit gölgesi: örtü 0.31, parlakta 1.0) → yalnız parlak pikseller
    mm &= b.astype(int).sum(2) > 150
    if mm.sum() < 200:
        continue
    r = float((np.abs(a.astype(int) - b.astype(int)).sum(2) > 30)[mm].mean())
    if r < esik:
        sh_ = int(s.shot[i])
        if RESIM and (sh_ not in en_kotu or r < en_kotu[sh_]):
            # Ön görülüp karartılmamış parlak pikseller macenta (yalnız Claude denetimi için)
            en_kotu[sh_] = r
            im = a.copy(); im[mm & ~(np.abs(a.astype(int) - b.astype(int)).sum(2) > 30)] = (255, 0, 255)
            cv2.imwrite(str(Path(RESIM) / f"c{sh_}_{i}.jpg"), cv2.resize(im, (640, 360)))
        kotu[sh_].append((i, round(i / f, 1), round(r, 2)))
print(f"bantlı kare {n_bant}, düşük örtü {sum(map(len, kotu.values()))}")
for sh, v in sorted(kotu.items()):
    print(f"  çekim {sh}: {len(v)} kare, {v[0][1]}-{v[-1][1]} sn, en düşük {min(x[2] for x in v)}")
sys.exit(1 if kotu else 0)
