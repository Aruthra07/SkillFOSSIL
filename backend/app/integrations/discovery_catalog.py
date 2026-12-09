import json
import random
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.integrations.media_commons import (
    VERIFIED_HERITAGE_IMAGES,
    normalize_image_list,
    normalize_image_record,
)
from app.models.atlas import CulturalPlace, HistoricalRecord
from app.models.gi import GIProduct
from app.models.heritage_ar import HeritageSite, HeritageTrail
from app.models.voyage import DestinationHighlight, RegionalFood


# Canonical Dial mapping (Section 2 strict mapping — never rely on array indices)
DIAL_CATEGORY_MAP: Dict[int, str] = {
    1: "MONUMENT",
    2: "CRAFT",
    3: "CULINARY",
    4: "HIDDEN_GEM",
    5: "MYSTERY",
    6: "EXPEDITION",
    7: "TEMPLE_ART",
}

WHEEL_CATEGORIES = (
    "DESTINATION",
    "CULINARY",
    "HISTORY_FACT",
    "HIDDEN_SPOT",
    "GI_CRAFT",
    "MONUMENT",
    "SURPRISE",
)

TRANSLATED_CATEGORY_LABELS: Dict[str, Dict[str, str]] = {
    "DESTINATION": {"en": "Destination", "ta": "மரபுத் தலம்", "hi": "विरासत गंतव्य"},
    "FOOD": {"en": "Traditional Food", "ta": "பாரம்பரிய உணவு", "hi": "पारंपरिक भोजन"},
    "CULINARY": {"en": "Culinary Heritage", "ta": "சமையல் மரபு", "hi": "पाक विरासत"},
    "HISTORY_FACT": {"en": "History Fact", "ta": "வரலாற்று உண்மை", "hi": "ऐतिहासिक तथ्य"},
    "MYSTERY": {"en": "Historical Mystery", "ta": "வரலாற்றுப் புதிர்", "hi": "ऐतिहासिक रहस्य"},
    "HIDDEN_SPOT": {"en": "Hidden Spot", "ta": "மறைந்திருக்கும் தலம்", "hi": "अन्वेषित स्थल"},
    "HIDDEN_GEM": {"en": "Hidden Gem", "ta": "மறைந்த அதிசயம்", "hi": "छिपा रत्न"},
    "GI_CRAFT": {"en": "GI Craft", "ta": "புவிசார் குறியீடு கைவினை", "hi": "GI शिल्प"},
    "CRAFT": {"en": "Craft Guild", "ta": "கைவினைக் கூடம்", "hi": "शिल्प परंपरा"},
    "MONUMENT": {"en": "Monument", "ta": "வரலாற்று நினைவுச்சின்னம்", "hi": "ऐतिहासिक स्मारक"},
    "EXPEDITION": {"en": "Expedition", "ta": "பயணத் தடம்", "hi": "अभियान मार्ग"},
    "TEMPLE_ART": {"en": "Temple Art", "ta": "கோவில் கலை & சிற்பம்", "hi": "मंदिर कला व शिल्प"},
    "SURPRISE": {"en": "Surprise Discovery", "ta": "ஆச்சரியக் கண்டுபிடிப்பு", "hi": "रोचक खोज"},
}

GI_IMAGE_LOOKUP = {
    "kancheepuram-silk": VERIFIED_HERITAGE_IMAGES["kanchipuram_silk"],
    "aranmula-kannadi": VERIFIED_HERITAGE_IMAGES["aranmula_kannadi"],
    "kondapalli-bommallu": VERIFIED_HERITAGE_IMAGES["kondapalli_toys"],
    "thanjavur-paintings": VERIFIED_HERITAGE_IMAGES["thanjavur_painting"],
    "thanjavur-art-plate": VERIFIED_HERITAGE_IMAGES["thanjavur_art_plate"],
    "madurai-sungudi": VERIFIED_HERITAGE_IMAGES["madurai_sungudi"],
    "chettinad-kottan": VERIFIED_HERITAGE_IMAGES["chettinad_kottan"],
}

TRAVEL_MODE_TRANSLATIONS: Dict[str, Dict[str, Dict[str, Any]]] = {
    "walking": {
        "en": {
            "label": "Walking",
            "persona": "The wandering explorer",
            "quotes": [
                "Walking all the way? Your feet deserve a heritage badge!",
                "Ancient stone steps were carved for unhurried footsteps—shall we wander the temple corridor?",
                "No horn, no hurry—even inscriptions whisper louder when you travel on foot.",
            ],
        },
        "ta": {
            "label": "நடைப்பயணம்",
            "persona": "திரியும் ஆய்வாளர்",
            "quotes": [
                "முழுவதும் நடந்து செல்லப் போகிறீர்களா? உங்கள் பாதங்களுக்கு ஒரு மரபுப் பதக்கம் காத்திருக்கிறது!",
                "பழமையான கல் மண்டபங்கள் அவசரமற்ற காலடிகளுக்காகவே செதுக்கப்பட்டன!",
                "சத்தமின்றி நடக்கும்போது கோவில் கல்வெட்டுகள் கூடக் கதை சொல்லத் தொடங்கும்.",
            ],
        },
        "hi": {
            "label": "पैदल यात्रा",
            "persona": "घूमक्कड़ अन्वेषक",
            "quotes": [
                "पूरा रास्ता पैदल? आपके कदम तो सचमुच धरोहर पदक के हकदार हैं!",
                "प्राचीन पत्थर की सीढ़ियां इत्मीनान से घूमने वालों के लिए ही तराशी गई थीं!",
                "शोर से दूर शांत चलें—अभिलेख भी पैदल यात्रियों से धीमे फुसफुसाते हैं।",
            ],
        },
    },
    "bicycle": {
        "en": {
            "label": "Bicycle",
            "persona": "The free spirit",
            "quotes": [
                "Breezing along the Cauvery bunds on two wheels—free as a folk ballad!",
                "Two wheels, dusty palm trails, and a pocket compass—ready for a village detour?",
                "Why watch canals from behind glass when your pedals can chase the morning mist?",
            ],
        },
        "ta": {
            "label": "மிதிவண்டி",
            "persona": "சுதந்திரப் பயணி",
            "quotes": [
                "காவிரிக் கரையோரம் காற்றோடு மிதிவண்டியில் பயணம் — நாட்டுப்புறப் பாடல் போல இனிமை!",
                "இரு சக்கரங்கள், பனைமரப் பாதை, கையில் திசைகாட்டி — கிராமத்து வழியில் பயணிப்போமா?",
                "காலைப் பனியைத் துரத்த மிதிவண்டியை விடச் சிறந்த வாகனம் ஏது?",
            ],
        },
        "hi": {
            "label": "साइकिल",
            "persona": "मुक्त यात्री",
            "quotes": [
                "कावेरी की पगडंडियों पर दो पहियों की सैर—लोकगीत सी आज़ादी!",
                "दो पहिये, ताड़ के रास्ते और जेब में कम्पास—गांव की मोड़ पर चलें?",
                "खिड़की के कांच से बाहर क्यों देखना जब पैडल सुबह की धुंध छू सकते हैं!",
            ],
        },
    },
    "bus": {
        "en": {
            "label": "Bus",
            "persona": "The local traveller",
            "quotes": [
                "No maps? No worries. Even ancient explorers asked the bus conductor!",
                "Window seat on the town express? Hold your brass ticket tight!",
                "Nothing introduces a town's stories faster than the morning bus past the banyan square.",
            ],
        },
        "ta": {
            "label": "பேருந்து",
            "persona": "உள்ளூர் பயணி",
            "quotes": [
                "நிலப்படம் இல்லையா? கவலையில்லை; பேருந்து நடத்துநரிடம் கேட்டாலே ஊர் வரலாறு தெரியும்!",
                "நகரப் பேருந்தின் ஜன்னல் ஓர இருக்கையா? பயணச்சீட்டைப் பத்திரமாகப் பிடியுங்கள்!",
                "ஆலமரச் சந்தியைக் கடக்கும் காலைப் பேருந்தைப் போல ஊரை அறிமுகம் செய்யும் வழி வேறில்லை.",
            ],
        },
        "hi": {
            "label": "बस",
            "persona": "स्थानीय यात्री",
            "quotes": [
                "नक्शा नहीं? चिंता मत कीजिए, प्राचीन खोजी भी कंडक्टर से रास्ता पूछते थे!",
                "खिड़की वाली सीट मिल गई? पीतल का टिकट संभाल कर रखें!",
                "बरगद चौराहे से गुजरती सुबह की बस जितनी जल्दी शहर की कहानी कोई नहीं सुनाता।",
            ],
        },
    },
    "train": {
        "en": {
            "label": "Train",
            "persona": "The long-distance adventurer",
            "quotes": [
                "Are we travelling in a bullock cart today, or shall we take the royal express?",
                "Pack your leather notebook—hot filter coffee awaits at the next heritage junction.",
                "Steel rails across temple rivers: window seats have been turning travellers into historians since 1856.",
            ],
        },
        "ta": {
            "label": "ரயில்",
            "persona": "தொலைதூர சாகசப் பயணி",
            "quotes": [
                "இன்று மாட்டுவண்டியில் செல்வோமா, அல்லது அரச விரைவு ரயிலைப் பிடிப்போமா?",
                "குறிப்பேட்டை எடுத்துக் கொள்ளுங்கள் — அடுத்த ரயில் நிலையத்தில் சுடச்சுட டிகிரி காபி காத்திருக்கிறது!",
                "ஆறுகளைக் கடக்கும் இரும்புப் பாதைகள் 1856 முதல் பயணிகளை வரலாற்றாசிரியர்களாக மாற்றியுள்ளன.",
            ],
        },
        "hi": {
            "label": "रेलगाड़ी",
            "persona": "लंबी दूरी का साहसी",
            "quotes": [
                "आज बैलगाड़ी से चलें या शाही एक्सप्रेस पकड़ें?",
                "चमड़े की नोटबुक बांध लें—अगले हेरिटेज जंक्शन पर गरमागरम फिल्टर कॉफी इंतज़ार कर रही है।",
                "नदियों के ऊपर से गुजरती पटरियाँ 1856 से मुसाफिरों को इतिहासकार बनाती आई हैं।",
            ],
        },
    },
    "car": {
        "en": {
            "label": "Car",
            "persona": "The royal road tripper",
            "quotes": [
                "Shall we travel like a king or explore like a curious villager?",
                "Ready to trade your comfortable sofa for a thousand-year-old adventure?",
                "Boot loaded with field sketches—five centuries of craft clusters lie one turn ahead.",
            ],
        },
        "ta": {
            "label": "மகிழுந்து",
            "persona": "அரசப் பயண விரும்பி",
            "quotes": [
                "அரசனைப் போலப் பயணிப்போமா, அல்லது ஆர்வமுள்ள கிராமத்தானைப் போலத் தேடுவோமா?",
                "வசதியான இருக்கையை விட்டு ஆயிரம் ஆண்டு காலச் சாகசத்திற்குப் புறப்படத் தயாரா?",
                "அடுத்த திருப்பத்திலேயே ஐந்து நூற்றாண்டு காலக் கைவினைக் கிராமங்கள் காத்திருக்கின்றன.",
            ],
        },
        "hi": {
            "label": "कार",
            "persona": "शाही सड़क यात्री",
            "quotes": [
                "राजा की तरह सफर करें या जिज्ञासु ग्रामवासी की तरह खोजबीन?",
                "आरामदायक सोफा छोड़कर हज़ार साल पुराने रोमांच पर निकलने को तैयार हैं?",
                "डिक्की में स्केचबुक रख लें—अगले ही मोड़ पर पाँच सदियों के शिल्प केंद्र हैं।",
            ],
        },
    },
    "bike": {
        "en": {
            "label": "Bike",
            "persona": "The wind chaser",
            "quotes": [
                "Goggles tucked, wind in your scarf—chasing fort ridges and weavers' looms!",
                "Swift as an ancient courier across temple towns—don't forget to pause for Jigarthanda.",
                "Every tight bazaar lane opens to a two-wheeler on a curiosity quest.",
            ],
        },
        "ta": {
            "label": "இருசக்கர வாகனம்",
            "persona": "காற்றைத் துரத்துபவர்",
            "quotes": [
                "காற்றை வென்று கோட்டை மலைகளையும் நெசவு வீதிகளையும் நோக்கிப் புறப்படுவோம்!",
                "பழங்காலத் தூதுவனைப் போலத் தேடினாலும் ஜிகர்தண்டா குடிக்க நிற்க மறக்காதீர்கள்!",
                "குறுகிய பழமையான கடைவீதிகள் அனைத்தும் இருசக்கரப் பயணத்திற்கே திறக்கின்றன.",
            ],
        },
        "hi": {
            "label": "बाइक",
            "persona": "हवा का साथी",
            "quotes": [
                "तेज़ हवा के संग किलों की पहाड़ियों और बुनकरों की गलियों की सैर!",
                "प्राचीन संदेशवाहक की तरह मंदिर नगरों की सैर—पर जिगरथंडा के लिए रुकना न भूलें।",
                "हर संकरी ऐतिहासिक गली दोपहिया खोजी के लिए खुल जाती है।",
            ],
        },
    },
}


def localize_food(fd: RegionalFood, lang: str = "en") -> Dict[str, Any]:
    lang = lang if lang in ("en", "ta", "hi") else "en"
    trans = json.loads(fd.translations_json or "{}").get(lang, {})
    ingredients = json.loads(fd.ingredients_json or "[]")
    venues = json.loads(fd.iconic_venues_json or "[]")
    img = normalize_image_record(json.loads(fd.image_json or "{}"))
    return {
        "id": fd.id,
        "slug": fd.slug,
        "name": trans.get("name") or fd.name,
        "original_name": fd.name,
        "local_name": fd.local_name,
        "place_id": fd.place_id,
        "district": fd.district,
        "state": fd.state,
        "region": trans.get("region") or f"{fd.district}, {fd.state}".strip(", "),
        "cuisine_subregion": fd.cuisine_subregion or fd.district,
        "dish_category": trans.get("dish_category") or fd.dish_category,
        "short_description": trans.get("short_description") or fd.short_description,
        "ingredients": trans.get("ingredients") or ingredients,
        "speciality_note": trans.get("speciality_note") or fd.speciality_note,
        "festival_tradition": trans.get("festival_tradition") or fd.festival_tradition,
        "iconic_venues": venues,
        "latitude": fd.latitude,
        "longitude": fd.longitude,
        "image": img,
        "source_name": fd.source_name,
        "source_url": fd.source_url,
        "verification_status": fd.verification_status,
    }


def localize_highlight(hl: DestinationHighlight, lang: str = "en") -> Dict[str, Any]:
    lang = lang if lang in ("en", "ta", "hi") else "en"
    trans = json.loads(hl.translations_json or "{}").get(lang, {})
    return {
        "id": hl.id,
        "stamp_code": hl.stamp_code,
        "stamp_title": trans.get("stamp_title") or hl.stamp_title,
        "stamp_subtitle": trans.get("stamp_subtitle") or hl.stamp_subtitle,
        "emblem_type": hl.emblem_type,
        "curiosity_fact": trans.get("curiosity_fact") or hl.curiosity_fact,
        "hidden_gem_name": trans.get("hidden_gem_name") or hl.hidden_gem_name,
        "hidden_gem_note": trans.get("hidden_gem_note") or hl.hidden_gem_note,
        "quiz_question": trans.get("quiz_question") or hl.quiz_question,
        "quiz_options": trans.get("quiz_options") or json.loads(hl.quiz_options_json or "[]"),
        "quiz_explanation": trans.get("quiz_explanation") or hl.quiz_explanation,
        "source_url": hl.source_url,
    }


def category_label(cat_id: str, lang: str = "en") -> str:
    lang = lang if lang in ("en", "ta", "hi") else "en"
    return TRANSLATED_CATEGORY_LABELS.get(cat_id, {}).get(lang) or cat_id.replace("_", " ").title()


def _normalize_category(raw: Optional[str], dial_number: Optional[int] = None) -> str:
    if dial_number is not None and dial_number in DIAL_CATEGORY_MAP:
        return DIAL_CATEGORY_MAP[dial_number]
    if not raw:
        return "SURPRISE"
    norm = raw.strip().upper().replace(" ", "_")
    alias_map = {
        "ANY": "SURPRISE",
        "SURPRISE": "SURPRISE",
        "DESTINATION": "DESTINATION",
        "FOOD": "CULINARY",
        "TRADITIONAL_FOOD": "CULINARY",
        "CULINARY": "CULINARY",
        "HISTORY_FACT": "HISTORY_FACT",
        "FACT": "HISTORY_FACT",
        "MYSTERY": "MYSTERY",
        "HIDDEN": "HIDDEN_SPOT",
        "HIDDEN_SPOT": "HIDDEN_SPOT",
        "HIDDEN_GEM": "HIDDEN_GEM",
        "CRAFT": "CRAFT",
        "GI_CRAFT": "GI_CRAFT",
        "MONUMENT": "MONUMENT",
        "EXPEDITION": "EXPEDITION",
        "TEMPLE_ART": "TEMPLE_ART",
    }
    return alias_map.get(norm, "SURPRISE")


def build_category_items(db: Session, category_id: str, lang: str = "en") -> List[Dict[str, Any]]:
    """
    Centralized strict category builder.
    Guarantees every returned item matches `category_id` cleanly — NEVER leaks food into craft or vice versa.
    """
    places = db.query(CulturalPlace).all()
    places_by_id = {p.id: p for p in places}
    highlights = db.query(DestinationHighlight).all()
    hl_by_place = {h.place_id: h for h in highlights}
    foods = db.query(RegionalFood).all()
    gi_rows = db.query(GIProduct).all()
    trails = db.query(HeritageTrail).filter(HeritageTrail.visibility == "public").all()
    sites = db.query(HeritageSite).filter(HeritageSite.visibility == "public").all()
    hist_records = db.query(HistoricalRecord).all()

    items: List[Dict[str, Any]] = []
    cat = category_id.upper()

    if cat == "DESTINATION":
        for p in places:
            gallery = normalize_image_list(json.loads(p.gallery_json or "[]"))
            hl = hl_by_place.get(p.id)
            hl_loc = localize_highlight(hl, lang) if hl else {}
            items.append(
                {
                    "id": f"dest-{p.id}",
                    "category_id": "DESTINATION",
                    "category_label": category_label("DESTINATION", lang),
                    "name": f"{p.name} ({p.local_name})" if p.local_name else p.name,
                    "region": f"{p.district}, {p.state}".strip(", "),
                    "location": p.name,
                    "description": p.cultural_significance or p.historical_background,
                    "interesting_fact": hl_loc.get("curiosity_fact") or p.architectural_style,
                    "significance": p.cultural_significance,
                    "image": gallery[0] if gallery else VERIFIED_HERITAGE_IMAGES["brihadeeswarar_wide"],
                    "source": p.source_name,
                    "source_url": p.source_url,
                    "related_attractions": [hl_loc["hidden_gem_name"]] if hl_loc.get("hidden_gem_name") else [],
                    "related_map_location": {
                        "latitude": p.latitude,
                        "longitude": p.longitude,
                        "atlas_href": f"/atlas?place={p.slug}",
                        "travel_href": f"/travel?dest={p.name}&lat={p.latitude}&lng={p.longitude}&place_id={p.id}",
                    },
                }
            )

    elif cat in ("CULINARY", "FOOD"):
        canon = "CULINARY" if cat == "CULINARY" else "FOOD"
        for f in foods:
            lf = localize_food(f, lang)
            items.append(
                {
                    "id": f"food-{f.id}",
                    "category_id": canon,
                    "category_label": category_label(canon, lang),
                    "name": lf["name"],
                    "region": lf["region"],
                    "location": f.district or f.state,
                    "description": lf["short_description"],
                    "interesting_fact": lf["speciality_note"] or lf["festival_tradition"],
                    "significance": f"Ingredients: {', '.join(lf['ingredients'][:4])}",
                    "image": lf["image"],
                    "source": f.source_name,
                    "source_url": f.source_url,
                    "related_attractions": [v.get("name") for v in lf["iconic_venues"] if v.get("name")],
                    "related_map_location": {
                        "latitude": f.latitude or 10.7828,
                        "longitude": f.longitude or 79.1318,
                        "atlas_href": f"/atlas?place={f.district}",
                        "travel_href": f"/travel?dest={f.district}&lat={f.latitude or 10.7828}&lng={f.longitude or 79.1318}",
                    },
                }
            )

    elif cat in ("GI_CRAFT", "CRAFT"):
        canon = "GI_CRAFT" if cat == "GI_CRAFT" else "CRAFT"
        for gp in gi_rows:
            items.append(
                {
                    "id": f"craft-{gp.id}",
                    "category_id": canon,
                    "category_label": category_label(canon, lang),
                    "name": gp.name,
                    "region": f"{gp.district}, {gp.state}".strip(", "),
                    "location": gp.district or gp.state,
                    "description": gp.description,
                    "interesting_fact": gp.traditional_method,
                    "significance": gp.communities_involved or gp.geographical_characteristics,
                    "image": GI_IMAGE_LOOKUP.get(gp.slug, VERIFIED_HERITAGE_IMAGES["kanchipuram_silk"]),
                    "source": "IP India Geographical Indications Registry",
                    "source_url": "https://search.ipindia.gov.in/GIRPublicSearch/",
                    "related_attractions": [gp.geographical_region],
                    "related_map_location": {
                        "latitude": gp.latitude or 12.8342,
                        "longitude": gp.longitude or 79.7036,
                        "atlas_href": f"/gi?highlight={gp.slug}",
                        "travel_href": f"/travel?dest={gp.district}&lat={gp.latitude or 12.8342}&lng={gp.longitude or 79.7036}",
                    },
                }
            )

    elif cat in ("HIDDEN_SPOT", "HIDDEN_GEM"):
        canon = "HIDDEN_SPOT" if cat == "HIDDEN_SPOT" else "HIDDEN_GEM"
        for hl in highlights:
            pl = places_by_id.get(hl.place_id)
            if not pl:
                continue
            gallery = normalize_image_list(json.loads(pl.gallery_json or "[]"))
            hl_loc = localize_highlight(hl, lang)
            items.append(
                {
                    "id": f"hidden-{hl.id}",
                    "category_id": canon,
                    "category_label": category_label(canon, lang),
                    "name": hl_loc["hidden_gem_name"],
                    "region": f"{pl.name}, {pl.state}",
                    "location": pl.name,
                    "description": hl_loc["hidden_gem_note"],
                    "interesting_fact": hl_loc["curiosity_fact"],
                    "significance": f"Lesser-known cultural site paired with {pl.name}",
                    "image": gallery[-1] if gallery else VERIFIED_HERITAGE_IMAGES["chettinad_mansion"],
                    "source": pl.source_name,
                    "source_url": hl.source_url or pl.source_url,
                    "related_attractions": [pl.name],
                    "related_map_location": {
                        "latitude": pl.latitude,
                        "longitude": pl.longitude,
                        "atlas_href": f"/atlas?place={pl.slug}",
                        "travel_href": f"/travel?dest={pl.name}&lat={pl.latitude}&lng={pl.longitude}&place_id={pl.id}",
                    },
                }
            )

    elif cat in ("HISTORY_FACT", "MYSTERY"):
        canon = "HISTORY_FACT" if cat == "HISTORY_FACT" else "MYSTERY"
        for hl in highlights:
            pl = places_by_id.get(hl.place_id)
            if not pl:
                continue
            gallery = normalize_image_list(json.loads(pl.gallery_json or "[]"))
            hl_loc = localize_highlight(hl, lang)
            items.append(
                {
                    "id": f"hist-{hl.id}",
                    "category_id": canon,
                    "category_label": category_label(canon, lang),
                    "name": hl_loc["stamp_title"],
                    "region": f"{pl.name}, {pl.state}",
                    "location": pl.name,
                    "description": hl_loc["curiosity_fact"],
                    "interesting_fact": hl_loc["quiz_explanation"],
                    "significance": hl_loc["stamp_subtitle"],
                    "image": gallery[0] if gallery else VERIFIED_HERITAGE_IMAGES["brihadeeswarar"],
                    "source": pl.source_name,
                    "source_url": hl.source_url or pl.source_url,
                    "related_attractions": [hl_loc["hidden_gem_name"]],
                    "related_map_location": {
                        "latitude": pl.latitude,
                        "longitude": pl.longitude,
                        "atlas_href": f"/atlas?place={pl.slug}",
                        "travel_href": f"/travel?dest={pl.name}&lat={pl.latitude}&lng={pl.longitude}&place_id={pl.id}",
                    },
                }
            )
        for hr in hist_records:
            pl = places_by_id.get(hr.place_id)
            if not pl:
                continue
            gallery = normalize_image_list(json.loads(pl.gallery_json or "[]"))
            items.append(
                {
                    "id": f"hrec-{hr.id}",
                    "category_id": canon,
                    "category_label": category_label(canon, lang),
                    "name": hr.title,
                    "region": f"{pl.name}, {pl.state}",
                    "location": pl.name,
                    "description": hr.summary,
                    "interesting_fact": f"Period: {hr.period_label} ({hr.epistemic_status})",
                    "significance": hr.period_label,
                    "image": gallery[0] if gallery else VERIFIED_HERITAGE_IMAGES["brihadeeswarar_wide"],
                    "source": pl.source_name,
                    "source_url": hr.source_url or pl.source_url,
                    "related_attractions": [pl.name],
                    "related_map_location": {
                        "latitude": pl.latitude,
                        "longitude": pl.longitude,
                        "atlas_href": f"/atlas?place={pl.slug}",
                        "travel_href": f"/travel?dest={pl.name}&lat={pl.latitude}&lng={pl.longitude}&place_id={pl.id}",
                    },
                }
            )

    elif cat == "MONUMENT":
        monument_slugs = {"thanjavur", "kanchipuram", "madurai", "kondapalli", "chettinad", "hampi", "konark", "tirunelveli"}
        for p in places:
            if p.slug in monument_slugs or any(w in p.place_category.lower() for w in ("temple", "fort", "monument", "mansion", "heritage")):
                gallery = normalize_image_list(json.loads(p.gallery_json or "[]"))
                hl = hl_by_place.get(p.id)
                hl_loc = localize_highlight(hl, lang) if hl else {}
                items.append(
                    {
                        "id": f"mon-{p.id}",
                        "category_id": "MONUMENT",
                        "category_label": category_label("MONUMENT", lang),
                        "name": p.name,
                        "region": f"{p.district}, {p.state}".strip(", "),
                        "location": p.name,
                        "description": p.historical_background,
                        "interesting_fact": hl_loc.get("curiosity_fact") or p.architectural_style,
                        "significance": p.architectural_style or p.cultural_significance,
                        "image": gallery[0] if gallery else VERIFIED_HERITAGE_IMAGES["brihadeeswarar_wide"],
                        "source": p.source_name,
                        "source_url": p.source_url,
                        "related_attractions": [p.architectural_style] if p.architectural_style else [],
                        "related_map_location": {
                            "latitude": p.latitude,
                            "longitude": p.longitude,
                            "atlas_href": f"/atlas?place={p.slug}",
                            "travel_href": f"/travel?dest={p.name}&lat={p.latitude}&lng={p.longitude}&place_id={p.id}",
                        },
                    }
                )
        for hs in sites:
            items.append(
                {
                    "id": f"site-{hs.id}",
                    "category_id": "MONUMENT",
                    "category_label": category_label("MONUMENT", lang),
                    "name": hs.name,
                    "region": hs.region,
                    "location": hs.region,
                    "description": hs.documented_history or hs.architectural_details,
                    "interesting_fact": f"Built / Dated: {hs.historical_period} ({hs.site_type})",
                    "significance": hs.historical_period,
                    "image": VERIFIED_HERITAGE_IMAGES["brihadeeswarar_wide"],
                    "source": "HeritageAR Verified Architecture Archive",
                    "source_url": "https://whc.unesco.org/en/list/250/",
                    "related_attractions": [hs.site_type],
                    "related_map_location": {
                        "latitude": hs.latitude,
                        "longitude": hs.longitude,
                        "atlas_href": f"/heritage/{hs.id}",
                        "travel_href": f"/travel?dest={hs.name}&lat={hs.latitude}&lng={hs.longitude}",
                    },
                }
            )

    elif cat == "TEMPLE_ART":
        temple_art_entries = [
            {
                "id": "tart-chola-plinth",
                "name": "Chola Granite Plinth Reliefs — Brihadeeswarar",
                "region": "Thanjavur, Tamil Nadu",
                "location": "Thanjavur",
                "description": "Living granite friezes and inscribed plinth carvings documenting dancers, musicians, and royal temple builders.",
                "interesting_fact": "Over 80 Bharatanatyam karanas and temple guild endowments are carved directly into stone walls.",
                "image": VERIFIED_HERITAGE_IMAGES["brihadeeswarar"],
                "lat": 10.7828,
                "lng": 79.1318,
                "atlas": "/atlas?place=thanjavur",
                "source_url": "https://whc.unesco.org/en/list/250/",
            },
            {
                "id": "tart-thanjavur-gold",
                "name": "Thanjavur Gold-Leaf & Gesso Paintings (GI #47)",
                "region": "Thanjavur, Tamil Nadu",
                "location": "Thanjavur",
                "description": "Sacred panel iconography sculpted with raised limestone-gum gesso and inlaid with pure gold leaf and precious stones.",
                "interesting_fact": "Artists press cloth over seasoned jackfruit wood boards before building multi-layered relief crowns.",
                "image": VERIFIED_HERITAGE_IMAGES["thanjavur_painting"],
                "lat": 10.7828,
                "lng": 79.1318,
                "atlas": "/gi?highlight=thanjavur-paintings",
                "source_url": "https://search.ipindia.gov.in/GIRPublicSearch/",
            },
            {
                "id": "tart-kailasanathar",
                "name": "Pallava Sandstone Carvings — Kailasanathar",
                "region": "Kanchipuram, Tamil Nadu",
                "location": "Kanchipuram",
                "description": "8th-century Pallava sandstone temple enclosing 58 miniature devotional cells lined with carved panels and faded fresco traces.",
                "interesting_fact": "One of the earliest surviving Dravidian sandstone structural temples in South India.",
                "image": VERIFIED_HERITAGE_IMAGES["kanchipuram_temple"],
                "lat": 12.8342,
                "lng": 79.7036,
                "atlas": "/atlas?place=kanchipuram",
                "source_url": "https://en.wikipedia.org/wiki/Kailasanathar_Temple,_Kanchipuram",
            },
            {
                "id": "tart-meenakshi",
                "name": "Pandyan & Nayak Gopuram Stucco — Madurai",
                "region": "Madurai, Tamil Nadu",
                "location": "Madurai",
                "description": "Towering multi-tiered sculptural gateways and pillared Ayiram Kaal Mandapam halls flanking the Vaigai River basin.",
                "interesting_fact": "Carved hall granite shafts portray botanical, musical, and astronomical iconography.",
                "image": VERIFIED_HERITAGE_IMAGES["madurai_courtyard"],
                "lat": 9.9195,
                "lng": 78.1193,
                "atlas": "/atlas?place=madurai",
                "source_url": "https://en.wikipedia.org/wiki/Meenakshi_Temple,_Madurai",
            },
            {
                "id": "tart-hampi-chariot",
                "name": "Garuda Stone Chariot & Musical Pillars — Hampi",
                "region": "Vijayanagara, Karnataka",
                "location": "Hampi",
                "description": "Vijayanagara granite carving tradition uniting sculpted temple chariots with resonant musical column clusters.",
                "interesting_fact": "Carved elephants in front of the chariot replace original stucco horses placed centuries ago.",
                "image": VERIFIED_HERITAGE_IMAGES["hampi_chariot"],
                "lat": 15.3350,
                "lng": 76.4600,
                "atlas": "/atlas?place=hampi",
                "source_url": "https://whc.unesco.org/en/list/241/",
            },
            {
                "id": "tart-konark-wheel",
                "name": "Astronomical Sundial Wheels — Konark Sun Temple",
                "region": "Puri, Odisha",
                "location": "Konark",
                "description": "24 elaborately engraved khondalite stone chariot wheels sculpted with foliage, celestial dancers, and timekeeping spokes.",
                "interesting_fact": "Cast shadows along concentric hubs measure time down to 1.5-minute intervals.",
                "image": VERIFIED_HERITAGE_IMAGES["konark_wheel"],
                "lat": 19.8876,
                "lng": 86.0945,
                "atlas": "/atlas?place=konark",
                "source_url": "https://whc.unesco.org/en/list/246/",
            },
        ]
        for ta in temple_art_entries:
            items.append(
                {
                    "id": ta["id"],
                    "category_id": "TEMPLE_ART",
                    "category_label": category_label("TEMPLE_ART", lang),
                    "name": ta["name"],
                    "region": ta["region"],
                    "location": ta["location"],
                    "description": ta["description"],
                    "interesting_fact": ta["interesting_fact"],
                    "significance": "Sculptural, architectural & sacred art heritage",
                    "image": ta["image"],
                    "source": "UNESCO WHC / ASI Public Heritage Records",
                    "source_url": ta["source_url"],
                    "related_attractions": [ta["location"]],
                    "related_map_location": {
                        "latitude": ta["lat"],
                        "longitude": ta["lng"],
                        "atlas_href": ta["atlas"],
                        "travel_href": f"/travel?dest={ta['location']}&lat={ta['lat']}&lng={ta['lng']}",
                    },
                }
            )

    elif cat == "EXPEDITION":
        curated_circuits = [
            {
                "id": "exp-chola-loom-trail",
                "name": "Chennai → Kanchipuram → Thanjavur Temple & Silk Trail",
                "region": "Northern & Cauvery Delta, Tamil Nadu",
                "location": "Kanchipuram to Thanjavur",
                "description": "Multi-stop heritage circuit linking Pallava sandstone temples & three-shuttle Korvai silk looms to Imperial Chola granite architecture.",
                "interesting_fact": "Pair Kanchipuram Kovil Idli breakfast with Thanjavur Degree Filter Coffee along Southern Railway corridors.",
                "image": VERIFIED_HERITAGE_IMAGES["brihadeeswarar_wide"],
                "lat": 10.7828,
                "lng": 79.1318,
                "travel": "/travel?dest=Thanjavur&lat=10.7828&lng=79.1318",
                "atlas": "/atlas?place=thanjavur",
                "stops": ["Kanchipuram", "Thanjavur"],
            },
            {
                "id": "exp-madurai-chettinad",
                "name": "Madurai Sangam Quarter → Chettinad Mansions & Athangudi",
                "region": "Southern Tamil Nadu Craft Corridor",
                "location": "Madurai & Sivaganga",
                "description": "Pair Madurai Sungudi tie-dye workshops and Jigarthanda stalls with Karaikudi Chettiar mansions and handmade Athangudi floor tiles.",
                "interesting_fact": "Covers textile dyeing, hand-poured glass-plate tile casting, and spice-route culinary traditions within 90 km.",
                "image": VERIFIED_HERITAGE_IMAGES["chettinad_mansion"],
                "lat": 10.0735,
                "lng": 78.7732,
                "travel": "/travel?dest=Chettinad%20(Karaikudi)&lat=10.0735&lng=78.7732",
                "atlas": "/atlas?place=chettinad",
                "stops": ["Madurai", "Chettinad (Karaikudi)"],
            },
            {
                "id": "exp-pamba-river-craft",
                "name": "Aranmula Riverfront Heritage & Speculum Mirror Expedition",
                "region": "Central Travancore Basin, Kerala",
                "location": "Aranmula",
                "description": "Journey along the Pamba River to see Aranmula Kannadi bronze casting workshops, Palliyodam snake-boat sheds, and Valla Sadya kitchens.",
                "interesting_fact": "Combines hereditary metallurgy with riverside temple performing traditions.",
                "image": VERIFIED_HERITAGE_IMAGES["aranmula_kannadi"],
                "lat": 9.3275,
                "lng": 76.6889,
                "travel": "/travel?dest=Aranmula&lat=9.3275&lng=76.6889",
                "atlas": "/atlas?place=aranmula",
                "stops": ["Aranmula"],
            },
        ]
        for cc in curated_circuits:
            items.append(
                {
                    "id": cc["id"],
                    "category_id": "EXPEDITION",
                    "category_label": category_label("EXPEDITION", lang),
                    "name": cc["name"],
                    "region": cc["region"],
                    "location": cc["location"],
                    "description": cc["description"],
                    "interesting_fact": cc["interesting_fact"],
                    "significance": "Curated multi-destination itinerary",
                    "image": cc["image"],
                    "source": "Archival Explorer Expedition Ledger",
                    "source_url": cc["atlas"],
                    "related_attractions": cc["stops"],
                    "related_map_location": {
                        "latitude": cc["lat"],
                        "longitude": cc["lng"],
                        "atlas_href": cc["atlas"],
                        "travel_href": cc["travel"],
                    },
                }
            )
        for tr in trails:
            items.append(
                {
                    "id": f"trail-{tr.id}",
                    "category_id": "EXPEDITION",
                    "category_label": category_label("EXPEDITION", lang),
                    "name": tr.title,
                    "region": tr.region,
                    "location": tr.region,
                    "description": tr.description,
                    "interesting_fact": f"Estimated walk duration: ~{tr.estimated_duration_hours} hours",
                    "significance": "Guided heritage walking & craft itinerary",
                    "image": VERIFIED_HERITAGE_IMAGES["brihadeeswarar_wide"],
                    "source": "HeritageAR Public Trail",
                    "source_url": "/heritage",
                    "related_attractions": [tr.region],
                    "related_map_location": {
                        "latitude": 10.7828,
                        "longitude": 79.1318,
                        "atlas_href": "/heritage",
                        "travel_href": f"/travel?dest={tr.region}",
                    },
                }
            )

    return items


def resolve_discovery(
    db: Session,
    category: Optional[str] = None,
    dial_number: Optional[int] = None,
    lang: str = "en",
    exclude_ids: Optional[List[str]] = None,
) -> Optional[Dict[str, Any]]:
    requested = _normalize_category(category, dial_number)
    resolved_cat = requested
    if requested == "SURPRISE":
        candidate_cats = ["DESTINATION", "CULINARY", "HISTORY_FACT", "HIDDEN_SPOT", "GI_CRAFT", "MONUMENT", "TEMPLE_ART", "EXPEDITION"]
        random.shuffle(candidate_cats)
        for c in candidate_cats:
            pool = build_category_items(db, c, lang=lang)
            if pool:
                resolved_cat = c
                break

    pool = build_category_items(db, resolved_cat, lang=lang)
    # Strict category validation guard — never allow items of another category into result
    validated_pool = [it for it in pool if it.get("category_id") == resolved_cat]
    if not validated_pool:
        return None

    excludes = set(exclude_ids or [])
    fresh = [it for it in validated_pool if it["id"] not in excludes]
    chosen = random.choice(fresh or validated_pool)
    return {
        "requested_category": requested,
        "resolved_category": resolved_cat,
        "item": chosen,
    }
