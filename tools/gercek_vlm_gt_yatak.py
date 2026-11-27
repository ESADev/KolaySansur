"""GT bölümlerine (A/B için) yatak puanı: ≥2 kişili çekimler, orta kare, CPU llama-server (--gpu: Vulkan; systemd altında ErrorInitializationFailed).
Tek kişili çekimler puanlanmaz (yatak/yakınlaşma iki kişi ister); A/B'de bu çekimlerin olası fazlası görünmez.
  python tools/gercek_vlm_gt_yatak.py got_s01e01 theboys_s01e01 hotd_s01e01 spartacus_s01e01"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from kolaysansur.gercek import vlm  # noqa: E402


def isler(ad):
    w = ROOT / "out/gercek" / ad
    return [w] if (w / "analysis.json").exists() else sorted(k for k in w.glob("klip_*") if (k / "vlm.json").exists())


def main():
    with open(ROOT / "out/gercek/vlm_gt_yatak.log", "a") as log:
        pr, url = vlm._sunucu("--gpu" in sys.argv, log)
        try:
            for ad in [x for x in sys.argv[1:] if not x.startswith("--")]:
                for w in isler(ad):
                    a = json.loads((w / "analysis.json").read_text())
                    vp = w / "vlm.json"
                    v = json.loads(vp.read_text())
                    fps, n = a["fps"], 0
                    for i, (b, e) in enumerate(a["shots"]):
                        r = v.get(str(i))
                        if r is None or "yatak" in r:
                            continue
                        if max((len(f.get("chars", [])) for f in a["frames"][b:e + 1]), default=0) < 2:
                            continue
                        j = vlm._kare(a["source"], (b + e) / 2 / fps)
                        if j:
                            r["yatak"] = round(vlm.p_yes(url, j, vlm.SORU["yatak"]), 4)
                            n += 1
                        if n % 50 == 0:
                            vp.write_text(json.dumps(v))
                    vp.write_text(json.dumps(v))
                    print(w, n, flush=True)
        finally:
            pr.terminate()
            pr.wait(20)


if __name__ == "__main__":
    main()
