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
# Seviyeye ek kural taşıyan modlar: ad → (taban seviye, çocuk olmayan tüm kadınlar karartılsın mı).
# 'kadin' = orta + yetişkin/genç her kadın karakter (yüz hariç) — kullanıcı isteği 2026-11-13.
MODES = {"kadin": ("orta", True)}
CHOICES = ("hafif", "orta", "kadin", "kati")   # arayüzde/CLI'da gösterilen sıra
# Çocuk ayrımı: WD 'child' (female_child etiketi çıkmıyor). Anya 0.93-0.99, MHA/CG liseliler 0;
# tek karede komşu çocuğun kafası kırpıma girince yetişkinde de 0.7 çıktı (Yor) → iz medyanı.
CHILD_MIN = 0.5
WOMAN_MIN = 0.5           # 1girl/multiple_girls: belirsizde 'female' varsayımı bu modda yetmez

# --------------------------------------------------------------------------- karakter etiketleri
# hafif: teşhir + göbek, kısa etek (bacağın çoğu açık), şort, uyluk, dar kostüm.
#        Kullanıcı ölçüsü (2026-11-13): "göğsü neredeyse açık, kalçasının dörtte biri görünüyor"
#        bir karakter en hafif seviyede bile sansürlenmeli. MHA S3E02 sonrası (2026-11-13): okul
#        eteği, açık karın, dar kahraman kostümü de hafifte ("hepsi; özellikle okul eteği").
# orta:  açık omuz/kolsuz, açık bacak, çorap/tayt ile belli olan bacak, büyük göğüs vurgusu.
# kati:  tesettür ölçüsü: açık kol, kısa kol, köprücük.
FEMALE = {
    "hafif": [
        # çıplaklık
        "nude", "completely_nude", "topless", "nipples", "breasts_out", "one_breast_out",
        "areola_slip", "nipple_slip", "bottomless", "no_pants", "groin", "partially_visible_vulva",
        "naked_towel", "naked_shirt", "naked_apron", "naked_sweater", "naked_ribbon", "nude_cover",
        # iç çamaşırı / mayo / gece kıyafeti
        "underwear", "underwear_only", "panties", "bra", "no_bra", "lingerie", "negligee",
        "babydoll", "thong", "g-string", "swimsuit", "bikini", "micro_bikini",
        "one-piece_swimsuit", "school_swimsuit", "competition_swimsuit", "slingshot_swimsuit",
        "bikini_armor", "sarashi", "towel",
        # göğüs teşhiri
        "cleavage", "sideboob", "underboob", "backboob", "cleavage_cutout", "underboob_cutout",
        "breast_cutout", "plunging_neckline", "see-through_cleavage", "breast_curtain",
        "breast_curtains", "covered_nipples", "breast_focus", "bouncing_breasts", "breast_press",
        "strap_between_breasts", "huge_breasts",
        # kalça / kasık teşhiri
        "pelvic_curtain", "hip_vent", "side_cutout", "ass_cutout", "crotch_cutout", "highleg",
        "highleg_leotard", "leotard", "playboy_bunny", "reverse_bunnysuit", "cameltoe", "ass_focus",
        "hip_focus", "pantyshot", "panty_peek", "upskirt", "microskirt", "micro_shorts",
        "sideless_outfit", "bodystocking", "harem_outfit", "fundoshi", "loincloth",
        # genel teşhir / kaza
        "revealing_clothes", "see-through", "wet_clothes", "wet_shirt", "latex", "impossible_clothes",
        "wardrobe_malfunction", "clothes_lift", "skirt_lift", "dress_lift", "shirt_lift", "wedgie",
        "strap_slip", "sexually_suggestive",
        # (eski orta) göbek, kısa etek/şort, uyluk, dar kıyafet
        # 'kisa_etek' sentetik: skirt/dress var, long_skirt/long_dress yok (decide.character_reasons)
        "kisa_etek",
        "midriff", "midriff_peek", "navel", "navel_cutout", "stomach_cutout", "crop_top", "tube_top",
        "miniskirt", "short_shorts", "thighs", "thick_thighs", "wide_hips", "zettai_ryouiki",
        "thigh_cutout", "side_slit", "skin_tight", "tight_clothes", "tight_shirt", "tight_dress",
        "bodysuit", "backless_outfit", "backless_dress", "strapless", "off_shoulder",
        "tank_top", "nightgown", "garter_straps", "garter_belt", "fishnets", "torn_clothes", "spread_legs",
        "skindentation", "partially_unbuttoned", "open_shirt", "clothing_cutout", "bare_back",
    ],
    "orta": [
        "bare_shoulders", "single_bare_shoulder", "sleeveless", "bare_legs", "shoulder_cutout",
        "thighhighs", "pantyhose", "tight_pants", "yoga_pants", "bike_shorts",
        # büyük göğüs vurgusu dekoltesiz kıyafette de çıkıyor (Tsunade kimonoda, kazakta)
        "large_breasts",
    ],
    "kati": [
        "bare_arms", "collarbone", "short_sleeves", "armpits",
    ],
}

# Erkek avret ölçüsü göbek–diz arası. Üstsüzlük fıkhen avret değil ve shounen'de çok yaygın
# (dövüş sahneleri, açık yelek) → yalnız `kati`.
MALE = {
    "hafif": [
        "nude", "completely_nude", "bottomless", "male_underwear", "underwear_only", "groin",
        "fundoshi", "loincloth", "swim_briefs", "sexually_suggestive",
    ],
    "orta": [
        # belinde havlu: avret örtülü; zaten çoğu banyo sahnesinde, o da atlanıyor
        "male_swimwear", "swim_trunks", "towel", "naked_towel", "short_shorts",
    ],
    "kati": [
        "topless_male", "bare_pectorals", "abs", "bare_legs", "navel", "large_pectorals",
        "pectoral_cleavage",
    ],
}

# --------------------------------------------------------------------------- sahne etiketleri
# Tüm kare üzerinde. Tetiklenirse sahnenin (shot) tamamına kategorinin aksiyonu uygulanır.
SCENE = {
    "hafif": [
        "kiss", "french_kiss", "surprise_kiss", "kissing_neck",
        "after_kiss", "groping", "grabbing_another's_breast",
        "grabbing_another's_ass", "straddling", "lying_on_person", "mixed-sex_bathing", "onsen",
        "bathing", "shared_bathing", "same-sex_bathing", "bath", "bathtub", "showering",
        "upskirt", "pantyshot",
    ],
    "orta": [
        "kissing_cheek", "kissing_forehead", "kissing_hand",
    ],
    "kati": [
        # Öpmek üzere: öpüşme olmadan kesmek gereksiz (kullanıcı, 2026-11-24, CSM E5 15:33)
        "imminent_kiss", "incoming_kiss",
        "hug", "hetero", "couple",
    ],
}

SCENE_CATEGORY = {
    **dict.fromkeys([
        "french_kiss", "groping", "grabbing_another's_breast", "grabbing_another's_ass",
        "straddling", "lying_on_person", "kiss", "imminent_kiss", "incoming_kiss",
        "surprise_kiss", "kissing_neck", "after_kiss", "kissing_cheek",
        "kissing_forehead", "kissing_hand",
    ], "yakinlasma"),
    **dict.fromkeys([
        "mixed-sex_bathing", "onsen", "bathing", "shared_bathing", "same-sex_bathing", "bath",
        "bathtub", "showering",
    ], "banyo"),
    **dict.fromkeys(["hug", "hetero", "couple"], "temas"),
    **dict.fromkeys(["upskirt", "pantyshot"], "etek_odak"),
}
# Alttan/etek odaklı çekim: kafa kadraj dışı + etek. Segmentasyon böyle karede karakter bulamıyor
# (MHA S3E02 4:50: skirt 0.95, head_out_of_frame 0.56, karakter yok) → karartılacak kimse yok, atlanır.
SKIRT_FOCUS = {"skirt": 0.8, "lower_body_or_headless": 0.3, "girl": 0.5, "long_max": 0.3}

# Kategori → (aksiyon, ses kapalı mı). Aksiyonlar GuvenliIzle ile aynı: skip | blur | black.
# skip: sahne videodan tamamen kırpılır (görüntü + ses).
CATEGORY_ACTION = {
    "yakinlasma": ("skip", False),
    "banyo": ("skip", False),
    "temas": ("blur", False),
    "rating:explicit": ("skip", False),
    "rating:questionable": ("blur", True),
    # Karakterde çıplaklık: karartmanın yanında çekim de atlanır (maske bir karede kaçarsa
    # çıplaklık görünmesin diye ikinci kilit).
    "ciplaklik": ("skip", False),
    "sekans": ("skip", False),
    "komsu": ("skip", False),     # atlanan çekimin kısa komşusu (video.KOMSU_K); sekans birleştirmesine girmez
    "etek_odak": ("skip", False),
    "sahipsiz": ("skip", False),     # sahibi bulunamayan açık teşhir (video.decide)
}
NUDITY_TAGS = {"nipples", "nude", "completely_nude", "bottomless", "naked_towel", "topless",
               "breasts_out", "nipple_slip", "areola_slip", "underwear_only"}
# Erkekte yalnız tam çıplaklık; 'kisa_havlu' = havlu + açık bacak (avret göbek-diz arası,
# bacağın çoğu açıksa havlu örtmüyor sayılır). decide.character_reasons üretir.
MALE_NUDITY_TAGS = {"nude", "completely_nude", "bottomless", "kisa_havlu"}
SHORT_TOWEL_LEGS = 0.5    # erkekte havluyla birlikte bu skorda bare_legs/thighs → kisa_havlu
NUDITY_STRONG = 0.8
# Tüm kareye bakan etiketleyicinin 'nude'u: karakter kırpımı kaçırınca (Mineta arkadan, kırpımda
# 0.41-0.47, karede 0.58-0.66) yakalar. 3 bölümde ≥0.55 tek yanlış alarm: insansız orman dumanı.
SCENE_NUDITY = 0.55       # tek örnekte bu skor yeter
NUDITY_REPEAT = 3         # ya da normal eşikte bu kadar örnek...
NUDITY_RATIO = 0.3        # ...veya çekimdeki karakter örneklerinin bu oranı
ACTION_ORDER = {"skip": 2, "blur": 1, "black": 1}   # aynı sahnede birden çok kategori: en ağırı

# --------------------------------------------------------------------------- booru_yolo bölgeleri
# Karakterin kutusuyla örtüşürse karakteri tetikler (tagger'ın kaçırdığına ikinci görüş).
# boob/sideb: açık göğüs, nopan: iç çamaşırsız bel, ass: açık popo, butt: kapalı popo,
# sprd/vsprd: açık bacak açma, split/vsplt: kapalı bacak açma, hip: yandan kalça, belly: bel.
BOORU = {
    "hafif": ["boob", "sideb", "nopan", "ass", "sprd", "vsprd"],
    # Kapalı sınıflar poz bildiriyor, açıklık değil; değerlendirmede gürültü çıktı:
    # split/vsplt bağdaş kuran erkeklerde, hip/butt etekli oturan kızda, belly herkeste.
    "orta": [],
    "kati": [],
}

# dbrating sınıfları → tüm kare blur
RATING = {
    "hafif": ["explicit", "questionable"],
    "orta": [],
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
    booru_threshold: float = 0.5
    # 'implied_kiss' ayak/bacak çekiminde de çıkıyor (CG R2E03: ayakkabı 0.58, bacak 0.64)
    # tek başına konuşan adama kiss:0.47 (CG R2E19); gerçek öpüşmeler 0.76-0.98
    # 'implied_kiss' listeden çıkarıldı: pratikte ayak/çizme çekiminde çıkıyor (CG, MHA 0.92-0.97)
    scene_overrides: dict = field(default_factory=lambda: {"kiss": 0.6})
    # Kalibrasyon: BangumiBase 16 seri × 8 karakter × 5 kare (2026-11-13) gözden geçirmesi.
    # Kritik etiketlerde düşük eşik (kaçırmak, fazla sansürden kötü); gürültülü etiketlerde yüksek.
    tag_overrides: dict = field(default_factory=lambda: {
        # Code Geass R2E03: kalabalık/uzak planlarda 'nude' 0.2-0.4 arası gürültü; gerçek
        # çıplaklık 0.7+ çıkıyor (sentetik 0.96, Mushoku 0.71).
        "nude": 0.45, "completely_nude": 0.45, "topless": 0.45, "breasts_out": 0.35,
        "nipple_slip": 0.3, "areola_slip": 0.3, "bottomless": 0.4, "underwear_only": 0.3,
        "cleavage": 0.4, "no_bra": 0.6, "underwear": 0.45, "panties": 0.45, "leotard": 0.5,
        "torn_clothes": 0.6, "nipples": 0.5, "breast_focus": 0.6, "covered_nipples": 0.55,
        "sexually_suggestive": 0.6,
        # Haikyuu S4E9: otobüsteki emniyet kemeri 0.44-0.47 (kıyafet kapalı)
        "strap_between_breasts": 0.6,
    })
    # Erkekte üstsüzlük `nude`/`groin`'i düşük skorla tetikliyor (Sanji, Mahito, Veldora)
    male_overrides: dict = field(default_factory=lambda: {
        "nude": 0.5, "completely_nude": 0.5, "groin": 0.5, "bottomless": 0.5, "male_underwear": 0.5,
    })
    booru_overrides: dict = field(default_factory=lambda: {"nopan": 0.7, "ass": 0.7})
    # dbrating: Danbooru vahşeti de questionable/explicit sayıyor; düşük güvenli tahmin
    # (Kimetsu iblis sahneleri 0.30-0.48) tetiklemesin. Gerçek vakalar ≥0.7 çıktı.
    # MHA S3E02: uçurum 0.67, orman dumanı 0.71, göz yakın planı 0.55, jenerik eskizi 0.60
    rating_min: dict = field(default_factory=lambda: {"explicit": 0.8, "questionable": 0.75})
    # Kırpımda insan yoksa (koltuk, at, konfeti segmentasyon hatası) karakter sayılmaz
    person_min: float = 0.3
    # Kare yüksekliğinin bu oranından kısa figürlerde etiketler güvenilmez (uzaktaki
    # 50 px'lik figüre 'nightgown' dendi); o kadar küçük figürde açıklık da seçilmiyor.
    min_char_height: float = 0.15
    # Kafası bulunmayan 'karakter' çoğu kez robot, patlama, sepetteki kıyafet, cihaz (CG R2E03).
    # Kafasız gövde planı gerçek de olabilir (Mushoku iç çamaşırı 0.90): yalnız çok kesin etiket sayılır.
    headless_min: float = 0.9
    all_women: bool = False   # MODES: çocuk olmayan tüm kadın karakterler karartılır

    def threshold(self, tag: str, gender: str = "female") -> float:
        if gender == "male" and tag in self.male_overrides:
            return self.male_overrides[tag]
        return self.tag_overrides.get(tag, self.tag_threshold)

    def booru_thr(self, cls: str) -> float:
        return self.booru_overrides.get(cls, self.booru_threshold)


def get_level(name: str) -> Level:
    base, all_women = MODES.get(name, (name, False))
    if base not in LEVELS:
        raise ValueError(f"Bilinmeyen seviye: {name}. Seçenekler: {', '.join(CHOICES)}")
    return Level(
        name=name,
        female_tags=_accumulate(FEMALE, base),
        male_tags=_accumulate(MALE, base),
        scene_tags=_accumulate(SCENE, base),
        booru_classes=_accumulate(BOORU, base),
        ratings=_accumulate(RATING, base),
        all_women=all_women,
    )


def all_tags() -> set:
    out: set = set()
    for table in (FEMALE, MALE, SCENE):
        for v in table.values():
            out.update(v)
    return out | {"1girl", "1boy", "multiple_girls", "multiple_boys", "otoko_no_ko", "solo",
                  "male_focus", "no_humans"}


# 'torn_clothes' ancak ten görünüyorsa: ağaç gölgesinin benekleri kıyafeti yırtık gösteriyor
# (Haikyuu S4E9 Shimizu 0.92; ten etiketi yalnız 1/29 örnekte, MHA'da gerçek yırtıklarda 58/81)
TORN_SKIN = ("cleavage", "midriff", "navel", "bare_shoulders", "bare_legs", "thighs", "bare_arms",
             "collarbone", "underwear", "bra", "nipples", "stomach", "bare_back")
TORN_SKIN_MIN = 0.35
SYNTHETIC = {"kisa_etek", "kisa_havlu"}   # etiketleyicide yok, decide üretir


def check_vocab(vocab: set) -> list[str]:
    """Sözlükte olmayan etiketleri döndürür (yazım hatası / sürüm farkı yakalamak için)."""
    return sorted(all_tags() - SYNTHETIC - vocab)
