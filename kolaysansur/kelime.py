"""Altyazı kelime süzgeci: küfür ve cinsel kelimeleri işaret dizisiyle (#$@!) değiştirir.

Kullanıcı (2026-12-01): "altyazıda uygunsuz kelimeler olabilir; seksi kelimesi geçtiğinde veya küfürlerde o kelimeyi
karartmak değil, sansürlendiğini belirtmek için soru işareti, dolar işareti koyabiliriz."

Yalnız açık liste (kök + bilinen ekler). Önek eşleşmesi Türkçede tehlikeli (göt → götürmek, sik → sikke), bu yüzden
riskli kökler tam kelime ya da sayılmış eklerle yazıldı. Bağlam isteyen ifadeler ("sleep with", "screw") listede yok:
cümle düzeyindeki yorum sözlü süzgecin (sozlu.py) işi. KS_ALTYAZI_SUZ=0 kapatır.
"""
from __future__ import annotations

import os
import re

ACIK = os.environ.get("KS_ALTYAZI_SUZ", "1") == "1"
ISARET = "#$@!%&"

_EN = r"""
(mother)?f+u+c+k\w* | fuckin\w* | f\*ck\w* | shit | shits | shitty | shitting | shithead\w* | shithole\w* | bullshit\w* | bitch\w* | bastard\w* | ass(hole|holes|es)? |
dick(s|head|heads)? | cock(s|sucker|suckers)? | cunt\w* | pussy | pussies | whore\w* | slut\w* | goddamn\w* | god\s+damn\w* |
sex | sexy | sexual\w* | horny | boobs? | tits | titties | nipples? | naked | nude | nudes | orgasm\w* | porn\w* |
blow\s?jobs? | hand\s?jobs? | hookers? | erections? | penis\w* | vagina\w* | testicles? | masturbat\w* | condoms? |
lingerie | strippers? | make\s+love | making\s+love | made\s+love | have\s+sex | had\s+sex | having\s+sex | screwing
"""

_TR = r"""
siktir\w* | hassiktir | sikeyim | sikerim | sikik\w* | sikiş\w* | sikmek | sikti\w* | sikim\w* | sik | sike | siki | sikini |
amk | amq | aq | amına | amını | amcık\w* | orospu\w* | piç | piçler\w* | piçi | piçin | yarrak\w* | yarağ\w* |
göt | götü | götün | götünü | götüne | götveren\w* | kahpe\w* | pezevenk\w* | ibne\w* | kaltak\w* | sürtük\w* | fahişe\w* |
seks\w* | seviş\w* | çıplak\w* | memeler\w* | memelerin\w* | mastürbasyon\w* | porno\w* | prezervatif\w* |
allah\s+kahretsin | lanet\s+olası
"""


def _desen(s: str) -> str:
    return "|".join(p.strip() for p in s.replace("\n", " ").split(" | ") if p.strip())


_RE = re.compile(r"(?<![\w])(" + _desen(_EN) + "|" + _desen(_TR) + r")(?![\w])", re.IGNORECASE | re.UNICODE)


def _isaret(m: re.Match) -> str:
    w = m.group(0)
    n = max(3, min(len(w.replace(" ", "")), 6))
    return "".join(ISARET[k % len(ISARET)] for k in range(n))


def suz(metin: str) -> str:
    """Tek altyazı metnindeki listedeki kelimeler → #$@!…"""
    return _RE.sub(_isaret, metin)


def suz_srt(text: str) -> str:
    out = []
    for line in text.replace("\r", "").split("\n"):
        if "-->" in line or line.strip().isdigit() or not line.strip():
            out.append(line)
        else:
            out.append(suz(line))
    return "\n".join(out)


_ASS_ETIKET = re.compile(r"(\{[^}]*\})")


def suz_ass(text: str) -> str:
    out = []
    for line in text.splitlines():
        if line.startswith("Dialogue:"):
            head, rest = line.split(":", 1)
            parts = rest.split(",", 9)
            if len(parts) == 10:
                # {\i1} gibi biçim etiketleri korunur, yalnız aradaki metin süzülür
                parts[9] = "".join(p if _ASS_ETIKET.fullmatch(p) else suz(p) for p in _ASS_ETIKET.split(parts[9]))
                line = head + ":" + ",".join(parts)
        out.append(line)
    return "\n".join(out) + "\n"
