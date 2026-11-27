"""TransNetV2 çekim olasılıkları (kolaysansur/gercek/transnet.py), mevcut dedektörle karşılaştırma için.
  python tools/gercek_transnet.py VIDEO --work WORK [--cpu]   → WORK/transnet.npz
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kolaysansur.gercek import transnet as T  # noqa: E402
from kolaysansur.gercek.transnet import cekimler  # noqa: E402,F401  (eski içe aktarımlar için)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("--work", required=True)
    ap.add_argument("--cpu", action="store_true")
    a = ap.parse_args()
    Path(a.work).mkdir(parents=True, exist_ok=True)
    p = T.olasilik(a.src, a.work, gpu=not a.cpu)
    print(len(p), "kare,", len(T.cekimler(p)), "çekim", file=sys.stderr)
