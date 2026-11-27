"""Denetim sayfası: kullanıcı haram görüntü görmeden sistemin atlama kararlarını denetler.

  python tools/gercek_denetim.py hazirla got_s01e01 [--kuru]   → research/gercek/denetim/veri/<bölüm>.json
  python tools/gercek_denetim.py serve [--port 8765]          → http://127.0.0.1:8765/

MUTLAK KURAL: veri dosyasına ve sayfaya video karesi, kırpıntısı, bulanık kare, maske/siluet GİRMEZ.
Girenler yalnız: metin (altyazı, etiketler), sayılar (sinyaller), COCO-17 iskelet noktaları (siyah zeminde çizgi)
ve 8×4 blokluk gri parlaklık mozaiği (renk yok: ten izi kalmasın).

Şüpheli aralıklar: (a) dış referans (VideoSkip .skp, insan yapımı), (b) bizim GT olayları, (c) sistemin atladığı
ama hiçbir referansta olmayan (fazla), (d) dış referansta olup sistemin kaçırdığı. Örtüşenler tek kart. Sıra:
sistem ile dış referansın çeliştiği saniye sayısı (çok olan başta), sonra GT ile dış referansın çelişkisi.

Poz: RTMO-m (OpenMMLab mmpose, Apache-2.0; body7 ile eğitilmiş tek aşamalı çok kişili poz), mmdeploy uçtan uca
ONNX, models/gercek/rtmo_m_body7_640.onnx. Ön işleme rtmlib RTMO ile aynı: BGR, normalizasyon yok, en uzun kenar
640, sağ-alt 114 dolgusu. YALNIZ CPU'da çalışır (GPU başka işte).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK))
from kolaysansur.gercek.disref import oku as disref_oku  # noqa: E402

DENETIM = KOK / "research" / "gercek" / "denetim"
VERI = DENETIM / "veri"
SAYFA = Path(__file__).resolve().parent / "gercek_denetim.html"
POZ_MODEL = KOK / "models" / "gercek" / "rtmo_m_body7_640.onnx"

# bölüm → [(skp, bilinen ofset sn)]
DISREF = {
    "got_s01e01": [("vs_5791", 2), ("vs_384", -64)],
    "theboys_s01e01": [("vs_4998", 0)],
    "hotd_s01e01": [("vs_381", -2)],
}
BIRLES = 3.0      # bu kadar sn'den yakın aralıklar tek kart
PENCERE = 15.0    # altyazı/sinyal bağlamı ±
MOZ_W, MOZ_H = 8, 4
MOZ_PAY = 5       # mozaik: atlama sınırının ± sn'si
CELISKI_MIN = 3   # sn: bu kadar fark etiket koyar
EXPOSED = {"meme": "FEMALE_BREAST_EXPOSED", "organ": "FEMALE_GENITALIA_EXPOSED", "popo": "BUTTOCKS_EXPOSED",
           "erkek_organ": "MALE_GENITALIA_EXPOSED", "anus": "ANUS_EXPOSED", "kadin_yuz": "FACE_FEMALE"}


# ---------------------------------------------------------------- yardımcılar
def video_yolu(work: Path) -> Path:
    a = work / "analysis.json"
    if a.exists():
        return Path(json.load(open(a))["source"])
    ad = work.name.split("_")[0]
    fs = sorted((Path.home() / "Videos" / "gercek" / ad).rglob("*.mkv"))
    if not fs:
        raise SystemExit(f"{work.name}: video bulunamadı")
    return fs[0]


def altyazi(video: Path, cache: Path) -> tuple[list, str]:
    """[(a, b, metin)], akış adı. SDH varsa onu, yoksa ilk eng akışını çıkarır."""
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "s", "-show_entries",
                                    "stream=index:stream_tags=language,title", "-of", "json", str(video)],
                                   capture_output=True, text=True, check=True).stdout)["streams"]
    eng = [s for s in pr if s.get("tags", {}).get("language") == "eng"]
    if not eng:
        return [], "yok"
    sdh = [s for s in eng if "sdh" in s.get("tags", {}).get("title", "").lower()]
    st = (sdh or eng)[0]
    ad = "eng SDH" if sdh else "eng"
    cache.mkdir(parents=True, exist_ok=True)
    srt = cache / f"altyazi_{st['index']}.srt"
    if not srt.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-map", f"0:{st['index']}", "-f", "srt",
                        str(srt)], check=True)
    out = []
    blok = re.split(r"\n\s*\n", srt.read_text(errors="ignore").replace("\r", ""))
    zs = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
    for b in blok:
        ls = b.strip().split("\n")
        for i, l in enumerate(ls):
            m = zs.search(l)
            if m:
                g = [int(x) for x in m.groups()]
                a = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
                e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
                metin = re.sub(r"<[^>]+>|\{[^}]+\}", "", " ".join(ls[i + 1:])).strip()
                if metin:
                    out.append((a, e, metin))
                break
    return out, ad


def birlestir(iv: list, tol: float) -> list:
    iv = sorted([list(x[:2]) for x in iv])
    out = []
    for a, b in iv:
        if out and a <= out[-1][1] + tol:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def saniyeler(iv) -> set:
    return {t for a, b in iv for t in range(int(np.floor(a)), int(np.ceil(b)))}


def kesis(iv, a, b):
    return [[max(x, a), min(y, b)] for x, y in iv if y > a and x < b]


# ---------------------------------------------------------------- poz (CPU, RTMO)
class Poz:
    def __init__(self):
        import onnxruntime as ort
        so = ort.SessionOptions()
        so.intra_op_num_threads = int(os.environ.get("DENETIM_THREADS", "8"))
        so.log_severity_level = 3
        self.sess = ort.InferenceSession(str(POZ_MODEL), so, providers=["CPUExecutionProvider"])

    def __call__(self, bgr: np.ndarray, skor=0.5, nms=0.45):
        import cv2
        h, w = bgr.shape[:2]
        r = min(640 / h, 640 / w)
        nh, nw = int(h * r), int(w * r)
        pad = np.full((640, 640, 3), 114, np.uint8)
        pad[:nh, :nw] = cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_LINEAR)
        x = np.ascontiguousarray(pad.transpose(2, 0, 1), np.float32)[None]
        dets, kps = self.sess.run(None, {"input": x})
        boxes, sc = dets[0, :, :4] / r, dets[0, :, 4]
        kp = kps[0]
        kp[..., :2] /= r
        idx = [i for i in np.argsort(-sc) if sc[i] >= skor]
        keep = []
        for i in idx:  # açgözlü IoU NMS
            ok = True
            for j in keep:
                xa, ya = max(boxes[i, 0], boxes[j, 0]), max(boxes[i, 1], boxes[j, 1])
                xb, yb = min(boxes[i, 2], boxes[j, 2]), min(boxes[i, 3], boxes[j, 3])
                inter = max(0, xb - xa) * max(0, yb - ya)
                ua = ((boxes[i, 2] - boxes[i, 0]) * (boxes[i, 3] - boxes[i, 1]) +
                      (boxes[j, 2] - boxes[j, 0]) * (boxes[j, 3] - boxes[j, 1]) - inter)
                if inter / max(ua, 1e-6) > nms:
                    ok = False
                    break
            if ok:
                keep.append(i)
        kisiler = []
        for i in keep[:8]:
            # [x/w, y/h, güven] × 17, 3 basamak: yalnız noktalar, görüntü yok
            k = [[round(float(np.clip(p[0] / w, 0, 1)), 3), round(float(np.clip(p[1] / h, 0, 1)), 3),
                  round(float(p[2]), 2)] for p in kp[i]]
            kisiler.append({"s": round(float(sc[i]), 2), "k": k})
        return kisiler


def kareler(video: Path, a: float, b: float, genislik=640):
    """[a, b] arasında 1 fps BGR kareler (yalnız bellek içinde; diske yazılmaz). → [(t, kare)]."""
    a = max(0.0, a)
    yuk = genislik * 9 // 16 // 2 * 2
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(video), "-an", "-sn",
           "-vf", f"fps=1,scale={genislik}:{yuk}", "-f", "rawvideo", "-pix_fmt", "bgr24", "pipe:1"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = genislik * yuk * 3
    k = 0
    while True:
        buf = p.stdout.read(n)
        if len(buf) < n:
            break
        yield a + k, np.frombuffer(buf, np.uint8).reshape(yuk, genislik, 3)
        k += 1
    p.wait()


def mozaik(bgr: np.ndarray) -> list:
    """8×4 area-ortalama, YALNIZ PARLAKLIK → 32 gri '#vvvvvv'. Renkli 16×9'da yakın planda ortada ten rengi
    leke seziliyordu (denetim ajanı 2026-11-27); kullanıcı hiçbir ten izi görmemeli. Amaç yalnız kesme/karanlık."""
    import cv2
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    m = cv2.resize(g, (MOZ_W, MOZ_H), interpolation=cv2.INTER_AREA)
    return ["#%02x%02x%02x" % (int(v), int(v), int(v)) for v in m.reshape(-1)]


# ---------------------------------------------------------------- hazırla
def hazirla(bolum: str, kuru: bool = False):
    work = KOK / "out" / "gercek" / bolum
    video = video_yolu(work)
    gt = json.load(open(KOK / "research" / "gercek" / "gt" / f"{bolum}.json"))
    dpath = work / "decision_kadin.json"
    karar = json.load(open(dpath)) if dpath.exists() else None

    dis = []
    for skp, o in DISREF.get(bolum, []):
        for a, b, k in disref_oku(KOK / "research" / "gercek" / "disref" / f"{skp}.skp"):
            if b + o > 0:
                dis.append({"a": max(0.0, a + o), "b": b + o, "etiket": k, "dosya": skp, "ofset": o})
    olay = [{"a": float(e["t"][0]), "b": float(e["t"][1]), "kat": e["kat"], "not": e.get("not", "")}
            for e in gt["olaylar"]]
    ek = [{"a": float(a), "b": float(b), "kat": "kismi"} for a, b in gt.get("kismi", [])] + \
         [{"a": float(a), "b": float(b), "kat": "erkek_ust"} for a, b in gt.get("erkek_ust", [])]

    sahne = []
    if karar:
        sahne = [s for s in karar["scenes"] if s["action"] == "skip"]
    sk_iv = birlestir([(s["start"], s["end"]) for s in sahne], 0.6)

    D = saniyeler([(x["a"], x["b"]) for x in dis])
    G = saniyeler([(x["a"], x["b"]) for x in olay])
    S = saniyeler(sk_iv)
    # Sistem dış referansı da girdi olarak kullanıyor (categories == ["disref"]): kıyas döngüsel olmasın diye
    # "öz" karar = dış referanstan gelen sahneler ve yalnız onlara komşu olduğu için atlananlar hariç.
    shot_kat = {x["shot"]: set(x["categories"]) for x in sahne}

    def dis_kaynakli(x):
        if set(x["categories"]) == {"disref"}:
            return True
        if set(x["categories"]) == {"komsu"}:
            ks = [int(m) for r in x["reasons"] for m in re.findall(r"komsu_(\d+)", r)]
            return bool(ks) and all(shot_kat.get(k) == {"disref"} for k in ks)
        return False
    for x in sahne:
        x["_dis"] = dis_kaynakli(x)
    oz_iv = birlestir([(x["start"], x["end"]) for x in sahne if not x["_dis"]], 0.6)
    S_oz = saniyeler(oz_iv)
    kume = birlestir([(x["a"], x["b"]) for x in dis] + [(x["a"], x["b"]) for x in olay] + sk_iv, BIRLES)

    alt, alt_ad = altyazi(video, work / "denetim")
    z = np.load(work / "tara.npz")
    zt = z["frame"] / float(z["fps"])
    cls = list(z["nn_classes"])
    nn = z["nn_conf"].astype(np.float32)
    fp = z["freepik"].astype(np.float32)
    seri = {ad: nn[:, cls.index(c)] for ad, c in EXPOSED.items()}
    seri["freepik_oy"] = fp[:, 2] + fp[:, 3]
    seri["freepik_y"] = fp[:, 3]

    kartlar = []
    for a, b in kume:
        sn_k = set(range(int(np.floor(a)), int(np.ceil(b))))
        d, g, s, so = D & sn_k, G & sn_k, S & sn_k, S_oz & sn_k
        kac = d - so if karar else set()   # öz kararla: dış ref sistemi kendisi "düzeltmiş" sayılmaz
        fazla = (s - d - G) if karar else set()
        def ciddi(x, y):  # ±2 sn el girişi sınırları yüzünden küçük farklar çelişki sayılmaz
            return len(x) >= max(CELISKI_MIN, 0.2 * max(len(y), 1))
        etiket = []
        if karar and ciddi(kac, d):
            etiket.append("kaçan (dış)")
        if karar and ciddi(g - s, g):
            etiket.append("kaçan (GT)")
        if karar and ciddi(fazla, s):
            etiket.append("fazla")
        if d and ciddi(d ^ g, d | g):
            etiket.append("GT≠dış")
        if not d:
            etiket.append("dış ref yok")
        if not {"kaçan (dış)", "kaçan (GT)", "fazla", "GT≠dış"} & set(etiket):
            etiket.append("uyumlu")
        oncelik = 10 * (len(d ^ so) if karar else 0) + 3 * len(d ^ g) + (len(s ^ g) if karar else 0)
        wa, wb = max(0.0, a - PENCERE), b + PENCERE
        m = (zt >= wa) & (zt <= wb)
        kart = {
            "id": f"{int(a)}-{int(b)}", "a": round(a, 2), "b": round(b, 2), "wa": round(wa, 2), "wb": round(wb, 2),
            "etiket": etiket, "oncelik": oncelik,
            "olcu": {"dis_sn": len(d), "gt_sn": len(g), "sistem_sn": len(s), "kacan_sn": len(kac),
                     "fazla_sn": len(fazla), "dis_kapsanan_sn": len(d & s), "oz_sn": len(so), "dis_oz_kapsanan_sn": len(d & so),
                     "gt_kacan_sn": len(g - s) if karar else 0},
            "dis": [dict(x, a=round(x["a"], 2), b=round(x["b"], 2)) for x in dis if x["b"] > wa and x["a"] < wb],
            "gt": [x for x in olay + ek if x["b"] > wa and x["a"] < wb],
            "sistem": [{"a": round(x["start"], 2), "b": round(x["end"], 2), "kat": x["categories"], "dis_kaynakli": x["_dis"],
                        "sebep": x["reasons"][:4]} for x in sahne if x["end"] > wa and x["start"] < wb],
            "sistem_birlesik": [[round(x, 2), round(y, 2)] for x, y in kesis(sk_iv, wa, wb)],
            "sistem_oz": [[round(x, 2), round(y, 2)] for x, y in kesis(oz_iv, wa, wb)],
            "altyazi": [{"a": round(x, 2), "b": round(y, 2), "m": t} for x, y, t in alt if y > wa and x < wb],
            "sinyal": {"t0": round(float(zt[m][0]), 2) if m.any() else wa, "adim": float(z["step"]),
                       **{k: (np.clip(v[m], 0, 1) * 100).round().astype(int).tolist() for k, v in seri.items()}},
        }
        # mozaik sınırları: sistemin atlama sınırları; yoksa dış ref / GT sınırları
        if karar:
            sinir = [x for iv in kesis(sk_iv, a - 1, b + 1) for x in iv]
        else:
            sinir = []
        if not sinir:
            sinir = [x for iv in birlestir([(x["a"], x["b"]) for x in kart["dis"] + [o for o in olay
                     if o["b"] > a and o["a"] < b]], 1) for x in iv]
        sn2 = []
        for x in sorted(sinir):
            if not sn2 or x - sn2[-1] > 3:
                sn2.append(x)
        kart["sinirlar"] = [round(x, 2) for x in sn2]
        kartlar.append(kart)

    kartlar.sort(key=lambda k: (-k["oncelik"], k["a"]))
    print(f"{bolum}: {len(kartlar)} kart, altyazı {alt_ad} ({len(alt)} satır), sistem kararı "
          f"{'var' if karar else 'YOK'}", flush=True)
    for k in kartlar:
        print(f"  {k['id']:>11s} öncelik {k['oncelik']:5d} {','.join(k['etiket']):30s} {k['olcu']}", flush=True)

    if not kuru:
        poz = Poz()
        t0 = time.time()
        eski = {}
        if (VERI / f"{bolum}.json").exists() and not os.environ.get("DENETIM_YENIDEN"):
            eski = {k["id"]: k for k in json.load(open(VERI / f"{bolum}.json"))["kartlar"] if "iskelet" in k}
        for n, k in enumerate(kartlar):
            e = eski.get(k["id"])
            if e and e["a"] == k["a"] and e["b"] == k["b"] and e["sinirlar"] == k["sinirlar"]:
                k["iskelet"], k["mozaik"] = e["iskelet"], e["mozaik"]
                print(f"  [{n + 1}/{len(kartlar)}] {k['id']}: önceki iskelet/mozaik kullanıldı", flush=True)
                continue
            iskelet, moz = [], []
            ihtiyac_moz = [(round(s) - MOZ_PAY, round(s) + MOZ_PAY) for s in k["sinirlar"]]
            ba = min([k["a"]] + [x for x, _ in ihtiyac_moz])
            bb = max([k["b"]] + [y for _, y in ihtiyac_moz]) + 1
            for t, kare in kareler(video, np.floor(ba), bb):
                if k["a"] - 0.5 <= t <= k["b"] + 0.5:
                    iskelet.append({"t": round(t, 2), "p": poz(kare)})
                if any(x <= t <= y for x, y in ihtiyac_moz):
                    moz.append({"t": round(t, 2), "c": mozaik(kare)})
            k["iskelet"], k["mozaik"] = iskelet, moz
            print(f"  [{n + 1}/{len(kartlar)}] {k['id']}: {len(iskelet)} iskelet karesi, {len(moz)} mozaik "
                  f"({time.time() - t0:.0f} sn)", flush=True)

    veri = {"bolum": bolum, "video": video.name, "altyazi_akisi": alt_ad, "sistem_karari": bool(karar),
            "karar_dosyasi": str(dpath.relative_to(KOK)) if karar else None,
            "disref": [f"{s} ofset {o:+d}" for s, o in DISREF.get(bolum, [])],
            "hazirlandi": time.strftime("%Y-%m-%d %H:%M"), "kartlar": kartlar}
    VERI.mkdir(parents=True, exist_ok=True)
    out = VERI / f"{bolum}{'.kuru' if kuru else ''}.json"
    tmp = out.with_suffix(".tmp")
    tmp.write_text(json.dumps(veri, ensure_ascii=False, separators=(",", ":")))
    tmp.replace(out)
    print(f"yazıldı: {out}", flush=True)


# ---------------------------------------------------------------- sunucu
AD = re.compile(r"^[a-z0-9_]{1,40}$")


class Isleyici(BaseHTTPRequestHandler):
    def _gonder(self, kod, govde: bytes, tur="application/json; charset=utf-8"):
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(govde)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(govde)

    def _json(self, kod, obj):
        self._gonder(kod, json.dumps(obj, ensure_ascii=False).encode())

    def do_GET(self):
        p = self.path.split("?")[0]
        if p in ("/", "/index.html"):
            return self._gonder(200, SAYFA.read_bytes(), "text/html; charset=utf-8")
        if p == "/api/bolumler":
            return self._json(200, sorted(f.stem for f in VERI.glob("*.json") if ".kuru" not in f.name))
        m = re.match(r"^/api/(veri|karar)/([^/]+)$", p)
        if m and AD.match(m.group(2)):
            f = (VERI if m.group(1) == "veri" else DENETIM) / f"{m.group(2)}.json"
            if f.exists():
                return self._gonder(200, f.read_bytes())
            return self._json(200 if m.group(1) == "karar" else 404, {} if m.group(1) == "karar" else
                              {"hata": "veri yok"})
        self._json(404, {"hata": "yok"})

    def do_POST(self):
        m = re.match(r"^/api/karar/([^/]+)$", self.path)
        if not m or not AD.match(m.group(1)) or not (VERI / f"{m.group(1)}.json").exists():
            return self._json(404, {"hata": "yok"})
        n = int(self.headers.get("Content-Length", 0))
        if n > 2_000_000:
            return self._json(413, {"hata": "büyük"})
        try:
            obj = json.loads(self.rfile.read(n))
            assert isinstance(obj, dict)
        except Exception:
            return self._json(400, {"hata": "json"})
        DENETIM.mkdir(parents=True, exist_ok=True)
        f = DENETIM / f"{m.group(1)}.json"
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1))
        tmp.replace(f)
        self._json(200, {"tamam": True, "kayit": len(obj)})

    def log_message(self, *a):
        pass


def serve(port: int):
    s = ThreadingHTTPServer(("127.0.0.1", port), Isleyici)
    print(f"denetim sayfası: http://127.0.0.1:{port}/", flush=True)
    s.serve_forever()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="kom", required=True)
    h = sp.add_parser("hazirla")
    h.add_argument("bolum", nargs="+")
    h.add_argument("--kuru", action="store_true", help="kare çözme/poz yok; yalnız kart listesi")
    s = sp.add_parser("serve")
    s.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    if a.kom == "hazirla":
        for b in a.bolum:
            hazirla(b if "_" in b else f"{b}_s01e01", a.kuru)
    else:
        serve(a.port)
