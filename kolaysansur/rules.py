"""Sansür seviyeleri: hangi etiket / bölge / rating neyi tetikler.

Etiketler `SmilingWolf/wd-eva02-large-tagger-v3` sözlüğünde (selected_tags.csv) doğrulandı;
`check_vocab()` yükleme sırasında tekrar kontrol eder.

Seviyeler birikimlidir: `orta` = `hafif` + kendi listesi, `kati` = `orta` + kendi listesi.

Ölçü İslami avret / tesettür:
- Kadın karakter: el ve yüz dışı. `kati` seviyesi açık kol/omuz/bacak ve vücut hattını belli eden
  kıyafeti de tetikler.
- Erkek karakter: göbek–diz arası. Üstsüzlük fıkhen avret değil ama gençlere yönelik içerikte
  fan service olarak kullanıldığı için `kati` seviyesine konuldu.
"""
from __future__ import annotations

from dataclasses import dataclass, field

LEVELS = ("hafif", "orta", "kati")

# --------------------------------------------------------------------------- karakter etiketleri
FEMALE = {
    "hafif": [
        "nude", "completely_nude", "topless", "nipples", "breasts_out", "one_breast_out",
        "areola_slip", "nipple_slip", "bottomless", "no_pants", "underwear", "panties", "bra",
        "lingerie", "underwear_only", "swimsuit", "bikini", "one-piece_swimsuit",
        "school_swimsuit", "competition_swimsuit", "naked_towel", "groin", "pantyshot", "upskirt",
        "partially_visible_vulva", "cameltoe", "sideboob", "underboob",
    ],
    "orta": [
        "cleavage", "midriff", "navel", "miniskirt", "microskirt", "short_shorts", "thighs",
        "thick_thighs", "zettai_ryouiki", "skin_tight", "impossible_clothes", "leotard", "bodysuit",
        "see-through", "wet_clothes", "towel", "covered_nipples", "breast_focus", "ass_focus",
        "ass", "huge_breasts", "large_breasts", "highleg", "backless_outfit", "revealing_clothes",
        "sexually_suggestive", "spread_legs",
    ],
    "kati": [
        "bare_shoulders", "off_shoulder", "strapless", "sleeveless", "bare_arms", "bare_legs",
        "collarbone", "tight_pants", "yoga_pants", "thighhighs", "crop_top", "short_sleeves",
    ],
}

MALE = {
    "hafif": [
        "nude", "completely_nude", "bottomless", "male_underwear", "underwear_only", "groin",
        "naked_towel",
    ],
    "orta": [
        "male_swimwear", "swim_trunks", "towel", "short_shorts", "sexually_suggestive",
    ],
    "kati": [
        "topless_male", "bare_pectorals", "abs", "bare_legs", "navel",
    ],
}

# --------------------------------------------------------------------------- sahne etiketleri
# Tüm kare üzerinde. Tetiklenirse sahnenin (shot) tamamına kategorinin aksiyonu uygulanır.
SCENE = {
    "hafif": [
        "french_kiss", "groping", "grabbing_another's_breast", "grabbing_another's_ass",
        "mixed-sex_bathing", "straddling", "lying_on_person",
    ],
    "orta": [
        "kiss", "imminent_kiss", "incoming_kiss", "surprise_kiss", "kissing_neck", "onsen",
        "bathing", "shared_bathing", "same-sex_bathing", "bath", "bathtub", "showering",
        "after_kiss", "implied_kiss",
    ],
    "kati": [
        "hug", "kissing_cheek", "kissing_forehead", "kissing_hand", "hetero", "couple",
    ],
}

SCENE_CATEGORY = {
    **dict.fromkeys([
        "french_kiss", "groping", "grabbing_another's_breast", "grabbing_another's_ass",
        "straddling", "lying_on_person", "kiss", "imminent_kiss", "incoming_kiss",
        "surprise_kiss", "kissing_neck", "after_kiss", "implied_kiss", "kissing_cheek",
        "kissing_forehead", "kissing_hand",
    ], "yakinlasma"),
    **dict.fromkeys([
        "mixed-sex_bathing", "onsen", "bathing", "shared_bathing", "same-sex_bathing", "bath",
        "bathtub", "showering",
    ], "banyo"),
    **dict.fromkeys(["hug", "hetero", "couple"], "temas"),
}

# Kategori → (aksiyon, ses kapalı mı). Aksiyonlar GuvenliIzle ile aynı: skip | blur | black.
# skip: sahne videodan tamamen kırpılır (görüntü + ses).
CATEGORY_ACTION = {
    "yakinlasma": ("skip", False),
    "banyo": ("skip", False),
    "temas": ("blur", False),
    "rating:explicit": ("skip", False),
    "rating:questionable": ("blur", True),
}
ACTION_ORDER = {"skip": 2, "blur": 1, "black": 1}   # aynı sahnede birden çok kategori: en ağırı

# --------------------------------------------------------------------------- booru_yolo bölgeleri
# Karakterin kutusuyla örtüşürse karakteri tetikler (tagger'ın kaçırdığına ikinci görüş).
# boob/sideb: açık göğüs, nopan: iç çamaşırsız bel, ass: açık popo, butt: kapalı popo,
# sprd/vsprd: açık bacak açma, split/vsplt: kapalı bacak açma, hip: yandan kalça, belly: bel.
BOORU = {
    "hafif": ["boob", "sideb", "nopan", "ass", "sprd", "vsprd"],
    "orta": ["split", "vsplt"],
    # `belly` (kapalı bel) test görsellerinde neredeyse her kadın karakterde çıktı → kullanılmıyor
    "kati": ["butt", "hip"],
}

# dbrating sınıfları → tüm kare blur
RATING = {
    "hafif": ["explicit"],
    "orta": ["questionable"],
    "kati": [],
}


def _accumulate(table: dict, level: str) -> set:
    out: set = set()
    for lv in LEVELS[: LEVELS.index(level) + 1]:
        out.update(table[lv])
    return out


@dataclass
class Level:
    name: str
    female_tags: set
    male_tags: set
    scene_tags: set
    booru_classes: set
    ratings: set
    tag_threshold: float = 0.35
    scene_threshold: float = 0.45
    booru_threshold: float = 0.35
    # Çıplaklık gibi kritik etiketlerde daha düşük eşik (kaçırmak, fazla sansürden kötü)
    tag_overrides: dict = field(default_factory=lambda: {
        "nude": 0.2, "completely_nude": 0.2, "topless": 0.2, "nipples": 0.2, "breasts_out": 0.2,
        "nipple_slip": 0.2, "areola_slip": 0.2, "bottomless": 0.2, "underwear_only": 0.25,
    })

    def threshold(self, tag: str) -> float:
        return self.tag_overrides.get(tag, self.tag_threshold)


def get_level(name: str) -> Level:
    if name not in LEVELS:
        raise ValueError(f"Bilinmeyen seviye: {name}. Seçenekler: {', '.join(LEVELS)}")
    return Level(
        name=name,
        female_tags=_accumulate(FEMALE, name),
        male_tags=_accumulate(MALE, name),
        scene_tags=_accumulate(SCENE, name),
        booru_classes=_accumulate(BOORU, name),
        ratings=_accumulate(RATING, name),
    )


def all_tags() -> set:
    out: set = set()
    for table in (FEMALE, MALE, SCENE):
        for v in table.values():
            out.update(v)
    return out | {"1girl", "1boy", "multiple_girls", "multiple_boys", "otoko_no_ko"}


def check_vocab(vocab: set) -> list[str]:
    """Sözlükte olmayan etiketleri döndürür (yazım hatası / sürüm farkı yakalamak için)."""
    return sorted(all_tags() - vocab)
