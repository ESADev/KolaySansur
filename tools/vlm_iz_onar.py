"""vlm_iz.json kırpım onarımı (2026-11-30): eski _iz_kirp izin bulunmadığı karelere düşüp < 3 kırpım veriyordu; bu
betik tüm iş dizinlerinde iz_puanla'yı yeniden çalıştırır (yalnız eksik kırpımlı izler yeniden sorulur, CPU)."""
import glob
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kolaysansur.gercek import vlm  # noqa: E402

isler = sorted(glob.glob(str(Path.home() / "Videos/gercek/korpus/*/*/vlm_iz.json")) + glob.glob("out/gercek/*/*/vlm_iz.json"))
for i, p in enumerate(isler):
    import json
    if json.loads(Path(p).read_text()).get("_bitti") == 6:
        continue
    t0 = time.time()
    vlm.iz_puanla(Path(p).parent, gpu=False)
    print(f"{i + 1}/{len(isler)} {Path(p).parent.parent.name}/{Path(p).parent.name} {time.time() - t0:.0f} sn", flush=True)
