"""research/gercek/zaman_defteri.tsv → son 24 saatte yöntem payı ve bu bloğun türü önerisi.
  python tools/zaman_orani.py            (kural: memory/arastirma-orani.md)
Kayıt bloğun SONUNDA yazılmalı (başta yazınca bitiş=başlangıç, süre 0 → oran bozuluyordu, 1 Ara 21:00)."""
import datetime as dt
from pathlib import Path
p = Path(__file__).resolve().parents[1] / "research/gercek/zaman_defteri.tsv"
now = dt.datetime.now(); t0 = now - dt.timedelta(hours=24); dk = {"ilerleme": 0.0, "yontem": 0.0}
for l in p.read_text().splitlines():
    if l.startswith("#") or not l.strip():
        continue
    a, b, tur, *_ = l.split("\t")
    tur = tur.replace("ö", "o")      # "yöntem" ve "yontem" aynı blok (2026-11-29: 3 blok sayılmadı)
    a, b = (dt.datetime.strptime(x, "%Y-%m-%d %H:%M") for x in (a, b))
    a = max(a, t0)
    if b > a and tur in dk:
        dk[tur] += (b - a).total_seconds() / 60
top = sum(dk.values()) or 1
pay = dk["yontem"] / top
print(f"son 24 sa: ilerleme {dk['ilerleme']:.0f} dk, yöntem {dk['yontem']:.0f} dk → yöntem payı %{100 * pay:.0f}")
print("BU BLOK:", "YÖNTEM (zorunlu)" if pay < 0.15 else "İLERLEME" if pay > 0.25 else "serbest (işin gerektirdiği)")
