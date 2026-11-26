"""Seçimli arayüz: `kolaysansur` argümansız çalıştırılınca açılır."""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import questionary
from prompt_toolkit.completion import PathCompleter
from questionary import Choice, Style

from .rules import CHOICES

VIDEO_EXT = {".mkv", ".mp4", ".webm", ".avi", ".mov", ".m4v"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}
HOME = Path(os.environ.get("KOLAYSANSUR_HOME", Path.home() / ".local/share/kolaysansur"))
WORK_ROOT = HOME / "work"

LEVEL_INFO = {
    "hafif": "hafif — çıplaklık, iç çamaşırı, mayo, dekolte, göbek, kısa etek/şort, dar kostüm; öpüşme ve banyo atlanır",
    "orta": "orta  — + açık omuz, kolsuz, açık bacak, çorap/tayt; yanaktan öpme",
    "kadin": "kadın — orta + çocuk olmayan tüm kadın karakterler (yüz hariç) karartılır",
    "kati": "katı  — + açık kol, kısa kol, köprücük; erkekte üstsüzlük; sarılma",
}

STYLE = Style([("qmark", "fg:#e5a50a bold"), ("question", "bold"), ("pointer", "fg:#e5a50a bold"),
               ("highlighted", "fg:#e5a50a bold"), ("selected", "fg:#57e389"), ("answer", "fg:#57e389 bold")])


def say(text: str, style: str = "") -> None:
    questionary.print(text, style=style)


def work_dir_for(video: Path, mod: str = "anime") -> Path:
    """Analiz klasörü. Gerçek mod ayrı alt klasörde: aynı video iki modda karışmasın."""
    p = video.resolve()
    root = WORK_ROOT if mod == "anime" else WORK_ROOT / mod
    return root / f"{p.stem}-{hashlib.sha1(str(p).encode()).hexdigest()[:8]}"


def _ask_mod() -> str | None:
    return questionary.select("İçerik türü:", choices=[
        Choice("anime — çizgi dizi/film", value="anime"),
        Choice("gerçek — canlı çekim film/dizi", value="gercek"),
    ], style=STYLE).ask()


def is_analyzed(work: Path) -> bool:
    return (work / "analysis.json").exists()


def _path_input(message: str, default: str = "", only_directories: bool = False):
    """Yol girişi. Tamamlama yalnız Tab ile; Enter her zaman doğrudan onaylar
    (questionary.path'te '/' yazınca açılan menü ilk Enter'ı yutuyordu)."""
    return questionary.text(
        f"{message} (Tab: tamamla)", default=default, style=STYLE,
        completer=PathCompleter(expanduser=True, only_directories=only_directories),
        complete_while_typing=False,
    ).ask()


def _ask_path(message: str, default: str = "") -> Path | None:
    ans = _path_input(message, default)
    if not ans:
        return None
    p = Path(ans.strip().strip("'\"")).expanduser()
    if not p.exists():
        say(f"  Bulunamadı: {p}", "fg:#f66151")
        return None
    return p


def _ask_levels() -> list[str] | None:
    return questionary.checkbox(
        "Hangi seviye(ler)? (boşlukla seç, enter ile onayla)",
        choices=[Choice(LEVEL_INFO[lv], value=lv, checked=(lv == "orta")) for lv in CHOICES],
        validate=lambda a: bool(a) or "En az bir seviye seç",
        style=STYLE,
    ).ask()


def _hms(sec: float) -> str:
    sec = int(sec)
    return f"{sec // 3600} sa {sec % 3600 // 60} dk" if sec >= 3600 else f"{sec // 60} dk {sec % 60} sn"


# ============================================================================ akışlar
def censor_flow() -> None:
    mod = _ask_mod()
    if mod is None:
        return
    src = _ask_path("Bölüm dosyası ya da seri klasörü:")
    if src is None:
        return
    if src.is_dir():
        videos = sorted(p for p in src.iterdir() if p.suffix.lower() in VIDEO_EXT)
        if not videos:
            say("  Bu klasörde video yok.", "fg:#f66151")
            return
        videos = questionary.checkbox(
            f"{len(videos)} video bulundu. Hangileri?",
            choices=[Choice(p.name, value=p, checked=True) for p in videos],
            validate=lambda a: bool(a) or "En az bir video seç", style=STYLE,
        ).ask()
        if not videos:
            return
    elif src.suffix.lower() in VIDEO_EXT:
        videos = [src]
    else:
        say(f"  Video değil: {src.name}", "fg:#f66151")
        return

    levels = _ask_levels()
    if not levels:
        return
    out_dir = _ask_path_new("Sansürlü videolar nereye kaydedilsin?", videos[0].parent / "sansurlu")
    if out_dir is None:
        return

    done = [v for v in videos if is_analyzed(work_dir_for(v, mod))]
    reanalyze = False
    if done:
        reanalyze = questionary.confirm(
            f"{len(done)} bölüm daha önce analiz edilmiş. Yeniden analiz edilsin mi? "
            "(Hayır: eski analiz kullanılır, çok daha hızlı)", default=False, style=STYLE).ask()
        if reanalyze is None:
            return
    todo = len(videos) if reanalyze else len(videos) - len(done)
    say(f"\n  {len(videos)} bölüm · seviye: {', '.join(levels)} · analiz edilecek: {todo} "
        f"(bölüm başına ~1-1,5 sa) · çıktı: {out_dir}", "fg:#99c1f1")
    if not questionary.confirm("Başlansın mı?", default=True, style=STYLE).ask():
        return
    run_jobs(videos, levels, out_dir, reanalyze, mod)


def _ask_path_new(message: str, default: Path) -> Path | None:
    ans = _path_input(message, str(default), only_directories=True)
    if not ans:
        return None
    p = Path(ans.strip().strip("'\"")).expanduser()
    p.mkdir(parents=True, exist_ok=True)
    return p


def run_jobs(videos: list[Path], levels: list[str], out_dir: Path, reanalyze: bool, mod: str = "anime",
             works: list[Path] | None = None) -> None:
    from .video import analyze_video, ensure_ffmpeg, render_video
    ensure_ffmpeg()
    analyzer = None
    results = []
    for n, video in enumerate(videos, 1):
        work = works[n - 1] if works else work_dir_for(video, mod)
        say(f"\n[{n}/{len(videos)}] {video.name}", "bold")
        try:
            if reanalyze or not is_analyzed(work):
                if analyzer is None:
                    say("  Modeller yükleniyor...", "fg:#99c1f1")
                    from .mod import backend
                    analyzer = backend(mod).analyzer()
                t = time.time()
                say("  Analiz ediliyor...", "fg:#99c1f1")
                analyze_video(video, work, analyzer)
                say(f"  Analiz bitti ({_hms(time.time() - t)})", "fg:#57e389")
            for lv in levels:
                out = out_dir / f"{video.stem}_{lv}.mp4"
                say(f"  Video üretiliyor: {lv}", "fg:#99c1f1")
                s = render_video(work, lv, out, quiet=True)
                results.append((video.name, lv, s))
                say(f"  ✓ {out.name}: {s['flagged_tracks']} karakter karartıldı, "
                    f"{s['skipped_seconds']} sn atlandı, {s['blurred_seconds']} sn bulanık", "fg:#57e389")
        except KeyboardInterrupt:
            say("\n  Durduruldu. Yarım kalan analiz bir sonraki çalıştırmada baştan yapılır.", "fg:#f66151")
            break
        except Exception as e:  # tek bölüm hatası diğerlerini durdurmasın
            say(f"  ✗ Hata: {e}", "fg:#f66151")
    if results:
        say(f"\nBitti. Çıktılar: {out_dir}", "bold fg:#57e389")


def rerender_flow() -> None:
    works = sorted((p for p in [*WORK_ROOT.glob("*"), *WORK_ROOT.glob("gercek/*")] if is_analyzed(p)),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    if not works:
        say("  Henüz analiz edilmiş bölüm yok.", "fg:#f66151")
        return
    choices = []
    for w in works:
        src = Path(json.loads((w / "analysis.json").read_text())["source"])
        note = "" if src.exists() else "  (kaynak video bulunamadı)"
        choices.append(Choice(f"{src.name}{note}", value=(w, src), disabled=note.strip() or None))
    picked = questionary.checkbox("Hangi bölümler?", choices=choices,
                                  validate=lambda a: bool(a) or "En az bir bölüm seç", style=STYLE).ask()
    if not picked:
        return
    levels = _ask_levels()
    if not levels:
        return
    out_dir = _ask_path_new("Nereye kaydedilsin?", picked[0][1].parent / "sansurlu")
    if out_dir is None:
        return
    run_jobs([src for _, src in picked], levels, out_dir, reanalyze=False, works=[w for w, _ in picked])


def image_flow() -> None:
    mod = _ask_mod()
    if mod is None:
        return
    src = _ask_path("Görsel dosyası:")
    if src is None or src.suffix.lower() not in IMAGE_EXT:
        if src is not None:
            say("  Görsel değil.", "fg:#f66151")
        return
    level = questionary.select("Seviye:", choices=[Choice(LEVEL_INFO[lv], value=lv) for lv in CHOICES],
                               default=LEVEL_INFO["orta"], style=STYLE).ask()
    if not level:
        return
    import cv2

    from .mod import backend
    from .decide import character_reasons, gender, is_person, pair_signal, scene_action, scene_reasons
    from .render import black_out, blur_frame, body_mask
    from .rules import get_level

    say("  Modeller yükleniyor...", "fg:#99c1f1")
    img = cv2.imread(str(src))
    L = get_level(level)
    scene, chars = backend(mod).analyzer()(img)
    out = img
    for i, ch in enumerate(chars, 1):
        r = character_reasons(ch.tags, ch.booru, L, (ch.box[3] - ch.box[1]) / img.shape[0], bool(ch.heads))
        g = "erkek" if gender(ch.tags) == "male" else "kadın"
        say(f"  Karakter {i} ({g}): " + ("SANSÜR — " + ", ".join(r) if r else "temiz"),
            "fg:#f66151" if r else "fg:#57e389")
        if r:
            out = black_out(out, body_mask(ch.mask, ch.heads))
    cats = scene_reasons(scene.rating, scene.tags, L, [gender(c.tags) for c in chars if c.heads],
                             sum(is_person(c.tags, L) for c in chars) >= 2
                             or any(pair_signal(c.tags) for c in chars))
    act = scene_action(c for c, _ in cats)
    if act:
        say(f"  Sahne: {act[0]} — " + ", ".join(r for _, r in cats), "fg:#f66151")
        out = blur_frame(out)
    dst = src.with_name(f"{src.stem}_sansurlu_{level}.jpg")
    cv2.imwrite(str(dst), out)
    say(f"  Kaydedildi: {dst}", "fg:#57e389")


def run() -> None:
    say("KolaySansur — anime için güvenli izleme", "bold fg:#e5a50a")
    actions = {
        "censor": censor_flow,
        "rerender": rerender_flow,
        "image": image_flow,
    }
    while True:
        choice = questionary.select("Ne yapmak istersin?", choices=[
            Choice("Bölüm sansürle (dosya ya da seri klasörü)", value="censor"),
            Choice("Analiz edilmiş bölümü başka seviyede üret", value="rerender"),
            Choice("Tek görsel dene", value="image"),
            Choice("Çık", value="exit"),
        ], style=STYLE).ask()
        if choice in (None, "exit"):
            return
        try:
            actions[choice]()
        except KeyboardInterrupt:
            say("  İptal.", "fg:#f66151")
