"""Korpusta ic ≥ 0.5 çekimi olan kliplerde vlm.ic_kadin_puanla (GPU, tek llama-server oturumu klip başına)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kolaysansur.gercek import vlm  # noqa: E402
for p in sorted((Path.home() / "Videos/gercek/korpus").glob("*/klip_*/vlm.json")):
    v = json.loads(p.read_text())
    if any(k.isdigit() and r.get("ic", 0) >= vlm.IC_KADIN_IC and "ic_kadin" not in r for k, r in v.items()):
        vlm.ic_kadin_puanla(p.parent, gpu="--cpu" not in sys.argv)
        print(p.parent.parent.name, p.parent.name, flush=True)
