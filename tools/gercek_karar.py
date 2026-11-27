"""Render etmeden karar: WORK/decision_<seviye>.json yazar (atlama ölçümü için hızlı döngü).
  python tools/gercek_karar.py out/gercek/got_s01e01 [kadin]"""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kolaysansur.video import decide

w = Path(sys.argv[1]); lv = sys.argv[2] if len(sys.argv) > 2 else "kadin"
a = json.loads((w / "analysis.json").read_text())
c = w / "ccip.npy"
d = decide(a, lv, np.load(c) if c.exists() else None, w)
(w / f"decision_{lv}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1))
