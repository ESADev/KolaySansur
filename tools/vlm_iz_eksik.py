"""vlm_iz.json'u hiç olmayan korpus kliplerinde iz_puanla'yı çalıştırır (2026-11-30: 89 klip; kadın düzeltmesi
(KADIN_VLM) ve iki/kafalı/kısa iz soruları bu kliplerde hiç devreye girmiyordu). CPU."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kolaysansur.gercek import vlm  # noqa: E402

isler = [p.parent for p in sorted((Path.home() / "Videos/gercek/korpus").glob("*/klip_*/analysis.json"))
         if not (p.parent / "vlm_iz.json").exists()]
for i, w in enumerate(isler):
    t0 = time.time()
    vlm.iz_puanla(w, gpu=False)
    print(f"{i + 1}/{len(isler)} {w.parent.name}/{w.name} {time.time() - t0:.0f} sn", flush=True)
