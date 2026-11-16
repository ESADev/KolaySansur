"""Ham analiz skorları + seviye → sansür kararı. Model çalıştırmaz, ucuzdur."""
from __future__ import annotations

from .rules import (ACTION_ORDER, CATEGORY_ACTION, CHILD_MIN, SCENE_CATEGORY, SHORT_TOWEL_LEGS, SKIRT_FOCUS, TORN_SKIN, TORN_SKIN_MIN,
                    WOMAN_MIN, Level)


UNIFORM_TAGS = ("school_uniform", "necktie")
UNIFORM_MIN = 0.7


def gender(tags: dict[str, float]) -> str:
    """'male' yalnızca erkek sinyali net baskınsa; belirsizse kadın kuralları (daha katı)."""
    girl = max(tags.get("1girl", 0), tags.get("multiple_girls", 0), tags.get("otoko_no_ko", 0))
    boy = max(tags.get("1boy", 0), tags.get("multiple_boys", 0))
    # Üstsüz erkek kırpımda 1boy zayıf kalabiliyor (Kimetsu'da kadın+nude sanıldı)
    if tags.get("topless_male", 0) >= 0.4 and girl < 0.5:
        return "male"
    return "male" if boy >= 0.35 and boy > girl else "female"


PERSON_TAGS = ("1girl", "1boy", "multiple_girls", "multiple_boys", "solo", "male_focus")
HEADLESS_BODY_H = 0.5          # kafasız ama kareyi dolduran beden...
HEADLESS_BODY_PERSON = 0.9     # ...ve kesin kişi: normal eşikler


def is_person(tags: dict[str, float], level: Level) -> bool:
    # 'no_humans' diyen kırpım insan değil (MHA otobüs sahnesi: no_humans 0.40 + nipples 0.95)
    if tags.get("no_humans", 0) >= 0.3:
        return False
    return max((tags.get(t, 0) for t in PERSON_TAGS), default=0) >= level.person_min


def character_reasons(tags: dict[str, float], booru: list[dict], level: Level,
                      rel_height: float = 1.0, has_head: bool = True, allow_body: bool = True) -> list[str]:
    """Karakteri tetikleyen sebepler; boşsa karakter temiz.
    rel_height: karakter kutusunun yüksekliği / kare yüksekliği."""
    if rel_height < level.min_char_height or not is_person(tags, level):
        return []
    g = gender(tags)
    wanted = level.male_tags if g == "male" else level.female_tags
    tags = dict(tags)
    if g == "female" and "kisa_etek" in wanted:
        # Etek/elbise var ama uzun değil → bacağın çoğu açık (okul eteği: skirt 0.84-0.95,
        # miniskirt yalnız 0.1-0.3 çıkıyor; MHA S3E02). Pantolon/şort varsa etek değildir.
        sk = max(tags.get("skirt", 0), tags.get("pleated_skirt", 0), tags.get("dress", 0))
        long_ = max(tags.get("long_skirt", 0), tags.get("long_dress", 0), tags.get("pants", 0))
        if sk >= 0.5 and long_ < 0.3:
            tags["kisa_etek"] = sk
    if max(tags.get(t, 0) for t in TORN_SKIN) < TORN_SKIN_MIN:
        tags.pop("torn_clothes", None)
    if max(tags.get(t, 0) for t in UNIFORM_TAGS) >= UNIFORM_MIN:
        # Gömlek + kravatlı üniformada 'bodysuit' yanlış (MHA S3E02 5:10 otobüs, Yaoyorozu 0.55);
        # kahraman kostümünde kravat/okul üniforması çıkmıyor
        tags.pop("bodysuit", None)
    if g == "male" and tags.get("topless_male", 0) < 0.3:
        # Giyinik erkekte havlu: alında ıslak havlu, boyunda havlu (MHA S3E02 Kota bayılmış, 0.80)
        tags.pop("towel", None)
        tags.pop("naked_towel", None)
    reasons = [f"{t}:{s:.2f}" for t, s in tags.items() if t in wanted and s >= level.threshold(t, g)]
    if g == "male" and tags.get("topless_male", 0) >= 0.3:
        # Üstsüz erkek: tagger alt kısım görünmese de 'nude' diyor (Mushoku, oturan çocuk 0.71).
        # Çıplaklığı ancak belden aşağısını gösteren etiketler kanıtlar.
        reasons = [r for r in reasons if not r.startswith(("nude:", "completely_nude:"))
                   or tags.get("bottomless", 0) >= 0.5 or tags.get("groin", 0) >= 0.5]
    if g == "male":
        towel = max(tags.get("towel", 0), tags.get("naked_towel", 0))
        legs = max(tags.get("bare_legs", 0), tags.get("thighs", 0))
        if towel >= level.tag_threshold and legs >= SHORT_TOWEL_LEGS:
            reasons.append(f"kisa_havlu:{min(towel, legs):.2f}")
    if level.all_women and g == "female":
        woman = max(tags.get("1girl", 0), tags.get("multiple_girls", 0))
        if woman >= WOMAN_MIN and tags.get("child", 0) < CHILD_MIN:
            reasons.append(f"kadin:{woman:.2f}")
    # Kafasız iz (el, segmentasyon hatası) yalnız çok yüksek skorla tetikler. İstisna: kareyi
    # dolduran ve kesin kişi olan beden (sırtı dönük, yüzü saçla kapalı: KNY S3E04 Daki, yan göğüs
    # 0.83-0.87 elenmişti) normal eşiklerle değerlendirilir. Video kararında yalnız hiçbir karesinde
    # kafası görülmeyen ize uygulanır (allow_body): kafası başka karede görülen izin kafasız karesi
    # çoğu kez kırpım hatası (MHA S3E02 Kaminari 'kız+etek' 0.94 sanıldı, kimlikle yayıldı).
    body = allow_body and rel_height >= HEADLESS_BODY_H and max(tags.get("1girl", 0), tags.get("1boy", 0)) >= HEADLESS_BODY_PERSON
    if not has_head and not body:
        reasons = [r for r in reasons if float(r.rsplit(":", 1)[1]) >= level.headless_min]
    reasons += [f"yolo:{b['cls']}:{b['score']:.2f}" for b in booru
                if b["cls"] in level.booru_classes and b["score"] >= level.booru_thr(b["cls"])
                # kadın bölgeleri (göğüs) erkekte tetiklemesin; açık popo/bacak açma herkeste
                and not (g == "male" and b["cls"] in {"boob", "sideb", "belly", "hip", "butt"})]
    return reasons


def pair_signal(tags: dict[str, float]) -> bool:
    """Tek kırpımda iki kişi: öpüşen ikiliyi segmentasyon çoğu kez tek karakter ayırıyor.
    Gerçek öpüşmelerde solo≈0 ve 1girl+1boy birlikte çıktı; tek yüz yakın planında solo yüksek."""
    if tags.get("solo", 0) >= 0.5:
        return False
    return (min(tags.get("1girl", 0), tags.get("1boy", 0)) >= 0.3
            or tags.get("multiple_girls", 0) >= 0.3 or tags.get("multiple_boys", 0) >= 0.3)


def scene_reasons(rating: dict[str, float], scene_tags: dict[str, float], level: Level,
                  genders: list[str] | None = None, pair: bool | None = None) -> list[tuple[str, str]]:
    """[(kategori, sebep)]; boşsa sahne temiz.

    genders: karedeki karakterlerin cinsiyetleri. Kadın yoksa rating tetiklemez: erkek
    karakterler kendi kurallarıyla değerlendirilir, üstsüz dövüş sahnesi tüm kareyi bulanıklaştırmasın.
    """
    out = [(SCENE_CATEGORY[t], f"{t}:{s:.2f}") for t, s in scene_tags.items()
           if t in level.scene_tags and s >= level.scene_overrides.get(t, level.scene_threshold)]
    if "upskirt" in level.scene_tags:   # etek odaklı / alttan çekim (rules.SKIRT_FOCUS)
        sk = max(scene_tags.get("skirt", 0), scene_tags.get("pleated_skirt", 0), scene_tags.get("miniskirt", 0))
        low = max(scene_tags.get("lower_body", 0), scene_tags.get("head_out_of_frame", 0))
        girl = max(scene_tags.get("1girl", 0), scene_tags.get("multiple_girls", 0))
        # Uzun etek/palto alttan çekimi değil (Haikyuu S4E9 3:39: Shimizu'nun uzun paltosu, long_skirt 0.75-0.83)
        long_ = max(scene_tags.get("long_skirt", 0), scene_tags.get("long_dress", 0))
        if (sk >= SKIRT_FOCUS["skirt"] and low >= SKIRT_FOCUS["lower_body_or_headless"] and girl >= SKIRT_FOCUS["girl"]
                and long_ < SKIRT_FOCUS["long_max"]):
            out.append(("etek_odak", f"etek_odak:{sk:.2f}"))
    top = max(rating, key=rating.get) if rating else None
    # Rating ancak karede bir kadın karakter varsa sayılır: karakter yokken (yumurta, krema,
    # hediye kutusu yakın planı) dbrating 'explicit' diyebiliyor (CG R2E03).
    female_present = genders is None or "female" in genders
    # Banyo da öyle: tek başına giyinik erkek lavabo başında 'bathtub' alıyor (CG R2E03 876. sn).
    if not female_present:
        out = [(c, r) for c, r in out if c != "banyo"]
    # Yakınlaşma için sahnede iki kişi gerekir: ya iki ayrı karakter ya da iki kişiyi birden
    # gösteren tek kırpım (pair_signal). Tek yüze, kayalığa 'kiss' dendi (MHA S3E02).
    # pair: bu koşul sağlandı mı (None: bilinmiyor, eleme yok).
    if pair is False:
        out = [(c, r) for c, r in out if c not in ("yakinlasma", "temas")]
    if top in level.ratings and female_present and rating[top] >= level.rating_min.get(top, 0):
        out.append((f"rating:{top}", f"rating:{top}:{rating[top]:.2f}"))
    return out


def scene_action(categories) -> tuple[str, bool] | None:
    """Kategorilerden en ağır aksiyon: (aksiyon, mute)."""
    acts = [CATEGORY_ACTION[c] for c in set(categories)]
    if not acts:
        return None
    action = max((a for a, _ in acts), key=ACTION_ORDER.get)
    return action, any(m for a, m in acts)
