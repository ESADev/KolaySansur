"""asr.json'u olup sozlu.json'u olmayan korpus kliplerinde sözlü süzgeç (klip başına ~1 sonnet çağrısı)."""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kolaysansur import sozlu  # noqa: E402
for p in sorted((Path.home() / "Videos/gercek/korpus").glob("*/klip_*/asr.json")):
    w = p.parent
    if (w / "sozlu.json").exists():
        continue
    t = time.time()
    s = sozlu.calistir(w, str(w / "klip.mkv"))
    print(f"{w.parent.name}/{w.name} {len(s['araliklar'])} aralık "
          f"{[a['sinif'][:4] for a in s['araliklar']]} {time.time() - t:.0f} sn", flush=True)
