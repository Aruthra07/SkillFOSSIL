import json
from sqlalchemy.orm import Session

from app.integrations.media_commons import VERIFIED_HERITAGE_IMAGES
from app.models.atlas import CulturalPlace, CulturalPractice, GeographicalRegion, HistoricalRecord, PlaceAlias
from app.models.culture import CulturalRecord
from app.models.editorial import RSSArticle, RSSSource, SourceProvenance
from app.models.gi import GIProduct, GIRegistration, GISource
from app.models.skill_fossil import Skill
from app.models.travel import TransportAgency, TransportStop
from app.models.voyage import DestinationHighlight, RegionalFood
from app.seed.seed_tn_gi_74 import seed_tn_gi_74
from app.seed.seed_voyage_expanded import seed_voyage_expanded


def seed_phase2(db: Session) -> None:
    if db.query(SourceProvenance).count() == 0:
        db.add_all([
            SourceProvenance(
                source_name="OpenStreetMap Nominatim",
                source_category="Geocoding",
                official_url="https://nominatim.openstreetmap.org/",
                license_name="ODbL (OpenStreetMap Contributors)",
                access_method="Server-side REST (1 req/s rate limit + DB cache)",
                attribution_requirement="© OpenStreetMap contributors",
            ),
            SourceProvenance(
                source_name="OpenStreetMap Overpass API",
                source_category="Nearby Discovery & Stays",
                official_url="https://overpass-api.de/",
                license_name="ODbL (OpenStreetMap Contributors)",
                access_method="Server-side Overpass QL + DB cache",
                attribution_requirement="© OpenStreetMap contributors",
            ),
            SourceProvenance(
                source_name="OSRM Routing (OpenStreetMap)",
                source_category="Routing",
                official_url="https://router.project-osrm.org/",
                license_name="BSD-2-Clause / ODbL",
                access_method="Server-side REST",
                attribution_requirement="Routing via OSRM & OpenStreetMap contributors",
            ),
            SourceProvenance(
                source_name="Intellectual Property India GI Registry",
                source_category="Geographical Indications",
                official_url="https://search.ipindia.gov.in/GIRPublicSearch/",
                license_name="Government Public Register",
                access_method="Verified Registry Import & CSV Ingestion",
                attribution_requirement="Office of the Controller General of Patents, Designs & Trade Marks (IP India)",
            ),
            SourceProvenance(
                source_name="CUMTA & Chennai Open Transit Feeds",
                source_category="Public Transport",
                official_url="https://opendata.cumta.org/",
                license_name="Open Transit Data (GTFS)",
                access_method="GTFS ZIP Ingestion",
                attribution_requirement="Chennai Unified Metropolitan Transport Authority / Participating Agencies",
            ),
        ])

    # Ensure all verified Heritage Journal RSS sources exist
    verified_feeds = [
        ("UNESCO World Heritage Centre", "Cultural Preservation", "https://whc.unesco.org/en/news/rss", "https://whc.unesco.org/en/news/", "UNESCO World Heritage Centre"),
        ("ScienceDaily — Archaeology", "History & Archaeology", "https://www.sciencedaily.com/rss/fossils_ruins/archaeology.xml", "https://www.sciencedaily.com/news/fossils_ruins/archaeology/", "ScienceDaily"),
        ("Smithsonian Magazine — History", "Research & Publications", "https://www.smithsonianmag.com/rss/history/", "https://www.smithsonianmag.com/history/", "Smithsonian Institution"),
        ("Archaeology Magazine", "History & Archaeology", "https://archaeology.org/feed/", "https://archaeology.org/", "Archaeological Institute of America"),
        ("The Collector — Art & History", "Art & Architecture", "https://www.thecollector.com/feed/", "https://www.thecollector.com/", "TheCollector"),
        ("Open Culture — Heritage & Arts", "Traditional Crafts", "https://www.openculture.com/feed", "https://www.openculture.com/", "Open Culture"),
        ("PIB Ministry of Culture (India)", "Regional Stories", "https://pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3", "https://pib.gov.in/", "Press Information Bureau, Government of India"),
    ]
    for fname, fcat, furl, fsite, fattr in verified_feeds:
        existing_src = db.query(RSSSource).filter(RSSSource.feed_url == furl).first()
        if not existing_src:
            db.add(RSSSource(name=fname, category=fcat, feed_url=furl, site_url=fsite, attribution=fattr))
        elif "UniqueViolation" in (existing_src.last_error or "") or "[SQL:" in (existing_src.last_error or ""):
            # Clear stale raw SQL error messages saved before per-article savepoint deduplication
            existing_src.last_error = ""
            if existing_src.last_fetched_at is not None:
                existing_src.reliability_status = "Active"
    db.flush()

    if db.query(CulturalPlace).count() == 0:
        reg_tn = GeographicalRegion(name="Tamil Nadu Heritage Corridor", district="Kanchipuram & Thanjavur", state="Tamil Nadu", country="India", centroid_lat=11.4, centroid_lng=79.1)
        reg_kl = GeographicalRegion(name="Central Travancore River Basin", district="Pathanamthitta", state="Kerala", country="India", centroid_lat=9.33, centroid_lng=76.69)
        reg_ap = GeographicalRegion(name="Krishna River Craft Belt", district="NTR / Krishna", state="Andhra Pradesh", country="India", centroid_lat=16.62, centroid_lng=80.54)
        db.add_all([reg_tn, reg_kl, reg_ap])
        db.flush()

        p_kanchi = CulturalPlace(
            slug="kanchipuram",
            name="Kanchipuram",
            local_name="காஞ்சிபுரம்",
            region_id=reg_tn.id,
            district="Kanchipuram",
            state="Tamil Nadu",
            country="India",
            latitude=12.8342,
            longitude=79.7036,
            place_category="Historic Temple & Handloom Town",
            historical_background="Ancient capital of the Pallava dynasty and prominent Chola and Vijayanagara urban center renowned for sandstone and granite temple architecture and handloom silk guilds.",
            cultural_significance="Center of Korvai three-shuttle mulberry silk weaving (GI Application No. 15) and historical South Indian scholarship.",
            architectural_style="Pallava Sandstone & Dravidian Temple Architecture",
            historical_periods_json=json.dumps(["Pallava (c. 4th–9th century CE)", "Chola & Vijayanagara", "Modern Handloom Era"]),
            communities_json=json.dumps(["Kanchipuram Handloom Silk Weavers"]),
            festivals_json=json.dumps(["Brahmotsavam", "Panguni Uthiram"]),
            visitor_facilities_json=json.dumps(["Rail & Bus Connectivity", "Public Drinking Water at Major Precincts"]),
            accessibility_info="Main temple courtyards are mostly ground-level stone; check individual precincts for ramp access.",
            source_name="IP India GI Registry & Public Heritage Records",
            source_url="https://en.wikipedia.org/wiki/Kanchipuram",
            verification_status="Verified Record",
        )
        p_thanjavur = CulturalPlace(
            slug="thanjavur",
            name="Thanjavur",
            local_name="தஞ்சாவூர்",
            region_id=reg_tn.id,
            district="Thanjavur",
            state="Tamil Nadu",
            country="India",
            latitude=10.7828,
            longitude=79.1318,
            place_category="UNESCO World Heritage & Craft Capital",
            historical_background="Imperial capital of the Medieval Cholas and later seat of the Thanjavur Nayaks and Marathas, anchored by the Brihadeeswarar Temple consecrated c. 1010 CE.",
            cultural_significance="Home to Great Living Chola Temple epigraphy, Thanjavur Paintings (GI #47), Thanjavur Art Plate (GI #63), and Carnatic music heritage.",
            architectural_style="Chola Dravidian Granite Architecture & Maratha Palace Courtyard",
            historical_periods_json=json.dumps(["Imperial Chola (9th–13th century CE)", "Nayak & Maratha Periods"]),
            communities_json=json.dumps(["Thanjavur Traditional Painters", "Metal Plate Artisans", "Temple Musicians"]),
            festivals_json=json.dumps(["Rajaraja Chola Sadaya Vizha", "Thyagaraja Aradhana (nearby Thiruvaiyaru)"]),
            visitor_facilities_json=json.dumps(["ASI Site Museum", "Railway Junction", "Wheelchair Ramp at Brihadeeswarar Main Entrance"]),
            accessibility_info="Brihadeeswarar outer courtyard provides stone-paved level paths and entry ramp assistance.",
            source_name="UNESCO World Heritage Centre & IP India GI Registry",
            source_url="https://whc.unesco.org/en/list/250/",
            verification_status="Verified Record",
        )
        p_madurai = CulturalPlace(
            slug="madurai",
            name="Madurai",
            local_name="மதுரை",
            region_id=reg_tn.id,
            district="Madurai",
            state="Tamil Nadu",
            country="India",
            latitude=9.9195,
            longitude=78.1193,
            place_category="Historic Sangam & Textile City",
            historical_background="One of South India's oldest continuously inhabited cities on the Vaigai River, historic center of Tamil Sangam literature and Pandyan/Nayak architecture.",
            cultural_significance="Associated with Madurai Sungudi tie-and-dye cotton textiles (GI #21) and monumental gopuram architecture.",
            architectural_style="Pandyan & Madurai Nayak Dravidian Architecture",
            historical_periods_json=json.dumps(["Sangam Era", "Pandyan Period", "Madurai Nayak Period"]),
            communities_json=json.dumps(["Sungudi Tie-Dye Artisans"]),
            festivals_json=json.dumps(["Chithirai Thiruvizha"]),
            visitor_facilities_json=json.dumps(["Airport", "Railway Junction", "Museum"]),
            source_name="Public Historical & GI Registry Records",
            source_url="https://en.wikipedia.org/wiki/Madurai",
            verification_status="Verified Record",
        )
        p_aranmula = CulturalPlace(
            slug="aranmula",
            name="Aranmula",
            local_name="ആറന്മുള",
            region_id=reg_kl.id,
            district="Pathanamthitta",
            state="Kerala",
            country="India",
            latitude=9.3275,
            longitude=76.6889,
            place_category="Heritage Craft & Riverine Village",
            historical_background="Historic settlement along the Pamba River in Kerala, noted for Parthasarathy Temple traditions, Vallam Kali snake-boat races, and Aranmula Kannadi metal mirrors.",
            cultural_significance="Origin of Aranmula Kannadi speculum bronze mirror craft (GI Application No. 3).",
            architectural_style="Traditional Kerala Timber & Laterite Architecture",
            historical_periods_json=json.dumps(["Traditional Lineage"]),
            communities_json=json.dumps(["Aranmula Vishwakarma Metalcraft Families"]),
            festivals_json=json.dumps(["Aranmula Uthrittathi Boat Race"]),
            source_name="IP India GI Registry",
            source_url="https://en.wikipedia.org/wiki/Aranmula",
            verification_status="Verified Record",
        )
        p_kondapalli = CulturalPlace(
            slug="kondapalli",
            name="Kondapalli",
            local_name="కొండపల్లి",
            region_id=reg_ap.id,
            district="NTR District",
            state="Andhra Pradesh",
            country="India",
            latitude=16.6186,
            longitude=80.5382,
            place_category="Fort & Traditional Toy Craft Town",
            historical_background="Hill-fort settlement near Vijayawada with 14th-century Reddy dynasty fort ruins and a centuries-old softwood carving guild.",
            cultural_significance="Origin of Kondapalli Bommallu Tella Poniki softwood toys (GI Application No. 44).",
            architectural_style="Deccan Hill Fortification & Artisan Quarter",
            historical_periods_json=json.dumps(["14th Century Fortification", "Early Modern Craft Guild"]),
            communities_json=json.dumps(["Aryakshatriya Woodcraft Artisans"]),
            source_name="IP India GI Registry",
            source_url="https://en.wikipedia.org/wiki/Kondapalli",
            verification_status="Verified Record",
        )
        db.add_all([p_kanchi, p_thanjavur, p_madurai, p_aranmula, p_kondapalli])
        db.flush()

        db.add_all([
            PlaceAlias(place_id=p_kanchi.id, alias_name="Kanchi", language_code="en"),
            PlaceAlias(place_id=p_kanchi.id, alias_name="காஞ்சிபுரம்", language_code="ta"),
            PlaceAlias(place_id=p_thanjavur.id, alias_name="Tanjore", language_code="en"),
            PlaceAlias(place_id=p_thanjavur.id, alias_name="தஞ்சாவூர்", language_code="ta"),
            HistoricalRecord(
                place_id=p_thanjavur.id,
                title="Consecration of Rajarajesvaram (Brihadeeswarar Temple)",
                period_label="c. 1010 CE",
                date_precision="verified",
                summary="Plinth inscriptions document royal endowments, temple artisans, musicians, and weavers supporting the Chola monument.",
                epistemic_status="Verified Record",
                source_url="https://whc.unesco.org/en/list/250/",
            ),
            CulturalPractice(
                place_id=p_kanchi.id,
                name="Korvai Three-Shuttle Silk Weaving",
                practice_type="Handloom & Textiles",
                description="Interlocking weft border weave linking solid silk body and zari border.",
                season_or_timing="Year-round pit-loom craft",
                source_url="https://search.ipindia.gov.in/GIRPublicSearch/",
            ),
        ])

    if db.query(GIProduct).count() == 0:
        gi_src = GISource(
            name="IP India Geographical Indications Public Registry (Verified Registry Summary)",
            publisher="Office of the Controller General of Patents, Designs & Trade Marks (IP India)",
            official_url="https://www.ipindia.gov.in/geographical-indications-track-application-list-of-registered-geographical-indications-and-authorised-users-part-a-register-list-of-registered-gi-of-india",
            document_reference="Part-A Registered Geographical Indications of India",
        )
        db.add(gi_src)
        db.flush()

        skill_korvai = db.query(Skill).filter(Skill.slug == "korvai-three-shuttle-silk-weaving").first()
        skill_aranmula = db.query(Skill).filter(Skill.slug == "aranmula-speculum-casting").first()

        gi_entries = [
            {
                "slug": "kancheepuram-silk",
                "name": "Kancheepuram Silk",
                "category": "Handloom and textiles",
                "state": "Tamil Nadu",
                "district": "Kanchipuram",
                "geographical_region": "Kanchipuram and surrounding weaving clusters, Tamil Nadu",
                "lat": 12.8342,
                "lng": 79.7036,
                "desc": "Handwoven pure mulberry silk sarees characterized by heavy silk-thread density, contrast borders joined via Korvai interlock, and silver-gilt zari motifs.",
                "method": "Three-shuttle pit-loom weaving with Korvai border interlocking and Adai pattern harness lifting.",
                "geo_char": "Regional temple-town guild tradition and specialized yarn degumming/dyeing water practices.",
                "history": "Evolved across centuries of Tamil Nadu temple and royal patronage; formally registered under India's GI Act in 2005.",
                "communities": "Kanchipuram handloom weaving cooperatives and master weaver families.",
                "materials": ["Mulberry Silk", "Silver-Gilt Zari"],
                "challenges": "Rising raw silk/zari input costs and competition from powerloom imitations.",
                "app_no": "15",
                "cert_no": "",
                "filing": "07-10-2004",
                "reg_date": "02-06-2005",
                "applicant": "Department of Handlooms and Textiles, Government of Tamil Nadu",
                "skill_id": skill_korvai.id if skill_korvai else None,
            },
            {
                "slug": "aranmula-kannadi",
                "name": "Aranmula Kannadi",
                "category": "Handicrafts",
                "state": "Kerala",
                "district": "Pathanamthitta",
                "geographical_region": "Aranmula, Pathanamthitta District, Kerala",
                "lat": 9.3275,
                "lng": 76.6889,
                "desc": "Unique front-surface metal-alloy mirror cast from copper and tin speculum bronze and hand-polished to mirror reflectivity without glass.",
                "method": "Two-part baked clay mould casting followed by progressive hand polishing using velvet cloth and oil.",
                "geo_char": "Alluvial river clay from the Pamba basin used for heat-resistant casting moulds.",
                "history": "One of the earliest crafts registered under India's Geographical Indications Act (Application No. 3).",
                "communities": "Hereditary Vishwakarma metalcraft families of Aranmula.",
                "materials": ["Copper", "Tin", "Pamba Clay"],
                "challenges": "Long apprenticeship periods and fragile brittle alloy breakage during polishing.",
                "app_no": "3",
                "cert_no": "",
                "filing": "08-12-2003",
                "reg_date": "19-09-2005",
                "applicant": "Vishwabrahmana Aranmula Metal Mirror Nirman Society",
                "skill_id": skill_aranmula.id if skill_aranmula else None,
            },
            {
                "slug": "kondapalli-bommallu",
                "name": "Kondapalli Bommallu",
                "category": "Handicrafts",
                "state": "Andhra Pradesh",
                "district": "NTR / Krishna",
                "geographical_region": "Kondapalli, Andhra Pradesh",
                "lat": 16.6186,
                "lng": 80.5382,
                "desc": "Lightweight carved wooden figurines made from Tella Poniki softwood, joined with tamarind-seed paste and painted in vivid traditional motifs.",
                "method": "Multi-part hand carving, sawdust-tamarind paste joining, lime-coat priming, and fine brush painting.",
                "geo_char": "Locally sourced Tella Poniki (Gyrocarpus jacquini) timber from the Kondapalli hills.",
                "history": "Traditional woodcraft centered in Kondapalli, registered under IP India GI Application No. 44.",
                "communities": "Aryakshatriya artisan families of Kondapalli.",
                "materials": ["Tella Poniki Softwood", "Tamarind Seed Paste", "Natural Pigments"],
                "challenges": "Sustainable sourcing of seasoned Tella Poniki wood and artisan youth retention.",
                "app_no": "44",
                "cert_no": "",
                "filing": "10-11-2005",
                "reg_date": "Registered",
                "applicant": "Kondapalli Wooden Toys Manufacturers Mutually Aided Cooperative Society",
                "skill_id": None,
            },
            {
                "slug": "thanjavur-paintings",
                "name": "Thanjavur Paintings",
                "category": "Art forms",
                "state": "Tamil Nadu",
                "district": "Thanjavur",
                "geographical_region": "Thanjavur, Tamil Nadu",
                "lat": 10.7828,
                "lng": 79.1318,
                "desc": "Classical South Indian panel paintings characterized by rich gesso relief work, gold foil application, and inlaid semi-precious stones.",
                "method": "Jackfruit/teak wood board preparation, cloth-chalk priming, limestone-gum gesso embossing, gold leaf application, and natural/mineral coloring.",
                "geo_char": "Developed in Thanjavur courtly and temple workshops.",
                "history": "Flourished from the Nayak and Maratha periods in Thanjavur; GI Application No. 47.",
                "communities": "Thanjavur traditional painter lineages.",
                "materials": ["Wooden Board", "Gold Foil", "Gesso Paste", "Semi-precious Stones"],
                "challenges": "Competition from machine-printed imitations without genuine gold leaf.",
                "app_no": "47",
                "cert_no": "",
                "filing": "04-01-2006",
                "reg_date": "16-05-2007",
                "applicant": "Thanjavur Oviya Padhukaapu Sangam",
                "skill_id": None,
            },
            {
                "slug": "thanjavur-art-plate",
                "name": "Thanjavur Art Plate",
                "category": "Handicrafts",
                "state": "Tamil Nadu",
                "district": "Thanjavur",
                "geographical_region": "Thanjavur, Tamil Nadu",
                "lat": 10.787,
                "lng": 79.1378,
                "desc": "Ornamental circular brass/copper platters featuring high-relief embossed silver and copper mythological medallions.",
                "method": "Pitch-backed repoussé and chasing in silver and copper sheets inlaid into a heavy brass base plate.",
                "geo_char": "Maratha-era Thanjavur royal metalcraft workshop lineage.",
                "history": "Registered under IP India GI Application No. 63 (2007).",
                "communities": "Thanjavur Vishwakarma metal-embossing artisans.",
                "materials": ["Brass", "Copper", "Silver"],
                "challenges": "High metal costs and painstaking manual repoussé labor.",
                "app_no": "63",
                "cert_no": "",
                "filing": "26-07-2006",
                "reg_date": "24-09-2007",
                "applicant": "Tamil Nadu Handicrafts Development Corporation (Poompuhar)",
                "skill_id": None,
            },
            {
                "slug": "madurai-sungudi",
                "name": "Madurai Sungudi",
                "category": "Handloom and textiles",
                "state": "Tamil Nadu",
                "district": "Madurai",
                "geographical_region": "Madurai, Tamil Nadu",
                "lat": 9.9195,
                "lng": 78.1193,
                "desc": "Fine cotton fabric decorated with rhythmic tiny resist-dyed dots (tie-and-dye) and traditional contrast borders.",
                "method": "Wax/thread knotting (bandhani resist) over fine cotton cloth followed by sequential natural/vat dye baths.",
                "geo_char": "Vaigai river water washing and Madurai Saurashtra textile dyeing heritage.",
                "history": "Registered under IP India GI Application No. 21 in December 2005.",
                "communities": "Madurai Sungudi tie-and-dye artisans.",
                "materials": ["Fine Cotton", "Natural & Vat Dyes", "Resist Thread"],
                "challenges": "Manual dot-tying time intensity compared to screen-printed dots.",
                "app_no": "21",
                "cert_no": "",
                "filing": "24-01-2005",
                "reg_date": "12-12-2005",
                "applicant": "Department of Handlooms and Textiles, Government of Tamil Nadu",
                "skill_id": None,
            },
            {
                "slug": "chettinad-kottan",
                "name": "Chettinad Kottan",
                "category": "Handicrafts",
                "state": "Tamil Nadu",
                "district": "Sivaganga",
                "geographical_region": "Chettinad (Karaikudi & Sivaganga), Tamil Nadu",
                "lat": 10.0735,
                "lng": 78.7732,
                "desc": "Intricately woven decorative and ceremonial baskets crafted from dyed palmyra palm leaves using traditional Chettinad motifs.",
                "method": "Splitting, curing, natural dyeing, and geometric plaiting of young palmyra fronds.",
                "geo_char": "Palmyra palm groves and Chettinad ceremonial household craft traditions.",
                "history": "Registered under IP India GI Application No. 200 (Certificate No. 185).",
                "communities": "Chettinad women palm-leaf weaving collectives.",
                "materials": ["Palmyra Palm Leaf", "Natural Dyes"],
                "challenges": "Declining transmission to younger craftspeople.",
                "app_no": "200",
                "cert_no": "185",
                "filing": "17-03-2010",
                "reg_date": "04-03-2013",
                "applicant": "Reviev Kottan (Palm Leafs Knitting) Society",
                "skill_id": None,
            },
        ]

        for entry in gi_entries:
            gp = GIProduct(
                slug=entry["slug"],
                name=entry["name"],
                category=entry["category"],
                state=entry["state"],
                district=entry["district"],
                geographical_region=entry["geographical_region"],
                latitude=entry["lat"],
                longitude=entry["lng"],
                description=entry["desc"],
                traditional_method=entry["method"],
                geographical_characteristics=entry["geo_char"],
                historical_evolution=entry["history"],
                communities_involved=entry["communities"],
                materials_json=json.dumps(entry["materials"]),
                current_challenges=entry["challenges"],
                linked_skill_id=entry["skill_id"],
                verification_status="Verified Official Registry Record",
            )
            db.add(gp)
            db.flush()
            db.add(
                GIRegistration(
                    gi_product_id=gp.id,
                    gi_source_id=gi_src.id,
                    application_number=entry["app_no"],
                    certificate_number=entry["cert_no"],
                    filing_date=entry["filing"],
                    registration_date=entry["reg_date"],
                    registration_status="Registered",
                    applicant_name=entry["applicant"],
                    official_registry_url="https://search.ipindia.gov.in/GIRPublicSearch/",
                )
            )

    if db.query(TransportAgency).count() == 0:
        ag_cmrl = TransportAgency(
            agency_code="cmrl_chennai",
            name="Chennai Metro Rail Limited (CMRL)",
            city="Chennai",
            mode="metro",
            official_url="https://chennaimetrorail.org/",
            gtfs_feed_url="https://opendata.cumta.org/",
            feed_status="official_portal_linked_awaiting_gtfs_import",
            feed_valid_until="Import GTFS ZIP in Admin / Transit API for full schedule",
        )
        ag_mtc = TransportAgency(
            agency_code="mtc_chennai",
            name="Metropolitan Transport Corporation (MTC Chennai)",
            city="Chennai",
            mode="bus",
            official_url="https://mtcbus.tn.gov.in/",
            gtfs_feed_url="https://opendata.cumta.org/",
            feed_status="official_portal_linked_awaiting_gtfs_import",
            feed_valid_until="Import GTFS ZIP in Admin / Transit API for full schedule",
        )
        ag_sr = TransportAgency(
            agency_code="southern_rail",
            name="Southern Railway — Chennai Suburban & Regional Rail",
            city="Chennai",
            mode="suburban_rail",
            official_url="https://enquiry.indianrail.gov.in/",
            feed_status="official_portal_linked_awaiting_gtfs_import",
            feed_valid_until="Check NTES for live train timings",
        )
        db.add_all([ag_cmrl, ag_mtc, ag_sr])
        db.flush()

        # Reference major verified station hubs (coordinates only; zero fabricated bus timings!)
        db.add_all([
            TransportStop(
                agency_id=ag_cmrl.id,
                stop_code="CMRL_CENTRAL",
                name="Puratchi Thalaivar Dr. M.G. Ramachandran Central Metro",
                stop_type="metro_station",
                latitude=13.0815,
                longitude=80.2755,
                city="Chennai",
                interchange_info="Interchange: Blue & Green Metro Lines + Chennai Central Suburban Rail",
            ),
            TransportStop(
                agency_id=ag_sr.id,
                stop_code="SR_KANCHI",
                name="Kanchipuram Railway Station",
                stop_type="railway_station",
                latitude=12.8396,
                longitude=79.7019,
                city="Kanchipuram",
                interchange_info="Chennai Beach–Chengalpattu–Arakkonam Suburban/MEMU Rail Corridor",
            ),
            TransportStop(
                agency_id=ag_sr.id,
                stop_code="SR_TJ",
                name="Thanjavur Junction Railway Station",
                stop_type="railway_station",
                latitude=10.7793,
                longitude=79.1394,
                city="Thanjavur",
                interchange_info="Southern Railway Main Line (~1.2 km from Brihadeeswarar Temple)",
            ),
        ])

    # Attach verified subject-matched Wikimedia Commons imagery to CulturalPlaces & CulturalRecords
    place_img_map = {
        "kanchipuram": [VERIFIED_HERITAGE_IMAGES["kanchipuram_temple"], VERIFIED_HERITAGE_IMAGES["kanchipuram_silk"]],
        "thanjavur": [
            VERIFIED_HERITAGE_IMAGES["brihadeeswarar_wide"],
            VERIFIED_HERITAGE_IMAGES["brihadeeswarar"],
            VERIFIED_HERITAGE_IMAGES["thanjavur_palace"],
            VERIFIED_HERITAGE_IMAGES["thanjavur_painting"],
        ],
        "madurai": [VERIFIED_HERITAGE_IMAGES["madurai"], VERIFIED_HERITAGE_IMAGES["madurai_courtyard"]],
        "aranmula": [VERIFIED_HERITAGE_IMAGES["aranmula_kannadi"], VERIFIED_HERITAGE_IMAGES["aranmula_sadya"]],
        "kondapalli": [VERIFIED_HERITAGE_IMAGES["kondapalli_fort"], VERIFIED_HERITAGE_IMAGES["kondapalli_toys"]],
    }
    for slug, imgs in place_img_map.items():
        pl = db.query(CulturalPlace).filter(CulturalPlace.slug == slug).first()
        if pl and len(json.loads(pl.gallery_json or "[]")) < len(imgs):
            pl.gallery_json = json.dumps(imgs)

    cr_img_map = {
        "kanchipuram-handloom-silk": [VERIFIED_HERITAGE_IMAGES["kanchipuram_silk"]],
        "athangudi-handmade-tiles": [VERIFIED_HERITAGE_IMAGES["athangudi_tiles"]],
        "aranmula-kannadi-metal-mirror": [VERIFIED_HERITAGE_IMAGES["aranmula_kannadi"]],
        "kondapalli-softwood-toys": [VERIFIED_HERITAGE_IMAGES["kondapalli_toys"]],
    }
    for slug, imgs in cr_img_map.items():
        cr = db.query(CulturalRecord).filter(CulturalRecord.slug == slug).first()
        if cr and (not cr.media_urls_json or cr.media_urls_json == "[]"):
            cr.media_urls_json = json.dumps(imgs)

    # Seed verified Regional Culinary Heritage & Traditional Foods
    places_by_slug = {p.slug: p for p in db.query(CulturalPlace).all()}
    if db.query(RegionalFood).count() == 0:
        food_seed = [
            {
                "slug": "kanchipuram-kovil-idli",
                "name": "Kanchipuram Kovil Idli",
                "local_name": "காஞ்சிபுரம் கோவில் இட்லி",
                "place_slug": "kanchipuram",
                "district": "Kanchipuram",
                "state": "Tamil Nadu",
                "dish_category": "Temple Prasadam & Spiced Steamed Cake",
                "short_description": "Fragrant fermented rice-lentil cylinders steamed inside dried mandharai (bauhinia) leaves with crushed black pepper, cumin, ginger, and pure ghee.",
                "iconic_venues": [
                    {"name": "Varadharaja Perumal Temple Prasadam Counter", "note": "Historic temple courtyard distribution point"},
                    {"name": "Ekambareswarar Sannadhi Traditional Eateries", "note": "Morning tiffin stalls near temple streets"},
                ],
                "lat": 12.8195,
                "lng": 79.7245,
                "image": VERIFIED_HERITAGE_IMAGES["kanchipuram_idli"],
                "source_url": "https://en.wikipedia.org/wiki/Kancheepuram_idli",
            },
            {
                "slug": "kanchipuram-puliyodarai",
                "name": "Kanchipuram Temple Puliyodarai",
                "local_name": "புளியோதரை",
                "place_slug": "kanchipuram",
                "district": "Kanchipuram",
                "state": "Tamil Nadu",
                "dish_category": "Famous Local Dish",
                "short_description": "Aged tamarind-spiced rice infused with roasted black sesame, curry leaves, fenugreek, and cold-pressed gingelly oil.",
                "iconic_venues": [
                    {"name": "Kanchipuram Agragaram & Temple Prasadam Kitchens", "note": "Traditional festive & temple preparation"},
                ],
                "lat": 12.8342,
                "lng": 79.7036,
                "image": VERIFIED_HERITAGE_IMAGES["puliyodarai"],
                "source_url": "https://en.wikipedia.org/wiki/Puliyogare",
            },
            {
                "slug": "thanjavur-degree-coffee",
                "name": "Kumbakonam–Thanjavur Degree Filter Coffee",
                "local_name": "டிகிரி காபி",
                "place_slug": "thanjavur",
                "district": "Thanjavur",
                "state": "Tamil Nadu",
                "dish_category": "Regional Beverage",
                "short_description": "Brass-filter Arabica chicory decoction poured from height between davara and tumbler into rich Cauvery-delta cow milk.",
                "iconic_venues": [
                    {"name": "Thanjavur Old Bus Stand & Palace Road Coffee Houses", "note": "Morning heritage tiffin & brass-filter cafés"},
                    {"name": "Kumbakonam Karuppur–Thanjavur Corridor Stalls", "note": "38 km heritage coffee belt"},
                ],
                "lat": 10.7870,
                "lng": 79.1378,
                "image": VERIFIED_HERITAGE_IMAGES["thanjavur_filter_coffee"],
                "source_url": "https://en.wikipedia.org/wiki/Indian_filter_coffee",
            },
            {
                "slug": "madurai-famous-jigarthanda",
                "name": "Madurai Jigarthanda",
                "local_name": "மதுரை ஜிகர்தண்டா",
                "place_slug": "madurai",
                "district": "Madurai",
                "state": "Tamil Nadu",
                "dish_category": "Traditional Snack & Sweet",
                "short_description": "Cooling heritage dessert drink layered with soaked almond gum (badam pisin), wild nannari sarsaparilla syrup, slow-reduced basundi milk, and handmade ice cream.",
                "iconic_venues": [
                    {"name": "Vilakkuthoon Famous Jigarthanda Junction", "note": "Historic Madurai landmark intersection near East Masi Street"},
                ],
                "lat": 9.9147,
                "lng": 78.1235,
                "image": VERIFIED_HERITAGE_IMAGES["madurai_jigarthanda"],
                "source_url": "https://en.wikipedia.org/wiki/Jigarthanda",
            },
            {
                "slug": "aranmula-valla-sadya",
                "name": "Aranmula Valla Sadya Tradition",
                "local_name": "ആറന്മുള വള്ളസദ്യ",
                "place_slug": "aranmula",
                "district": "Pathanamthitta",
                "state": "Kerala",
                "dish_category": "Famous Local Dish",
                "short_description": "Ceremonial plantain-leaf vegetarian banquet of over 40 dishes including injipuli, erissery, avial, and palpayasam offered alongside snake-boat hymns.",
                "iconic_venues": [
                    {"name": "Aranmula Parthasarathy Temple Oottupura Hall", "note": "Seasonal Valla Sadya host courtyard along Pamba River"},
                ],
                "lat": 9.3275,
                "lng": 76.6889,
                "image": VERIFIED_HERITAGE_IMAGES["aranmula_sadya"],
                "source_url": "https://en.wikipedia.org/wiki/Aranmula_Valla_Sadya",
            },
            {
                "slug": "kondapalli-pootharekulu",
                "name": "Coastal Andhra Pootharekulu",
                "local_name": "పూతరేకులు",
                "place_slug": "kondapalli",
                "district": "NTR / Krishna",
                "state": "Andhra Pradesh",
                "dish_category": "Traditional Snack & Sweet",
                "short_description": "Delicate wafer-thin edible starch wrappers baked over heated earthen pots and folded with organic jaggery, cardamom, and clarified ghee.",
                "iconic_venues": [
                    {"name": "Kondapalli & Vijayawada Traditional Sweet Houses", "note": "Hand-folded Andhra festive sweetmakers"},
                ],
                "lat": 16.6186,
                "lng": 80.5382,
                "image": VERIFIED_HERITAGE_IMAGES["kondapalli_pootharekulu"],
                "source_url": "https://en.wikipedia.org/wiki/Pootharekulu",
            },
        ]
        for fd in food_seed:
            pl = places_by_slug.get(fd["place_slug"])
            db.add(
                RegionalFood(
                    slug=fd["slug"],
                    name=fd["name"],
                    local_name=fd["local_name"],
                    place_id=pl.id if pl else None,
                    district=fd["district"],
                    state=fd["state"],
                    dish_category=fd["dish_category"],
                    short_description=fd["short_description"],
                    iconic_venues_json=json.dumps(fd["iconic_venues"]),
                    latitude=fd["lat"],
                    longitude=fd["lng"],
                    image_json=json.dumps(fd["image"]),
                    source_url=fd["source_url"],
                )
            )

    # Seed Destination Highlights, Stamps & Interactive Quizzes
    if db.query(DestinationHighlight).count() == 0:
        hl_seed = [
            {
                "place_slug": "thanjavur",
                "stamp_code": "STAMP-TNJ-CHOLA",
                "stamp_title": "Granite Vimana Seal",
                "stamp_subtitle": "Thanjavur · 1010 CE Chola Dispatch",
                "emblem_type": "temple",
                "curiosity_fact": "Brihadeeswarar's outer plinth walls preserve Chola-era stone inscriptions recording names of temple weavers, dancers, metalworkers, and musicians.",
                "hidden_gem_name": "Saraswathi Mahal Manuscript Library",
                "hidden_gem_note": "Within the Thanjavur Maratha Palace lies one of Asia's oldest surviving palm-leaf and paper manuscript collections.",
                "quiz_question": "Which craft tradition in Thanjavur uses limestone-gum gesso relief topped with pure gold foil over wood?",
                "quiz_options": ["Thanjavur Paintings (GI #47)", "Sungudi Tie-Dye", "Aranmula Alloy Casting", "Kondapalli Toy Carving"],
                "quiz_correct_index": 0,
                "quiz_explanation": "Thanjavur Paintings (GI Application No. 47) are famous for embossed gesso work coated in gold foil and inlaid stones.",
                "source_url": "https://whc.unesco.org/en/list/250/",
            },
            {
                "place_slug": "kanchipuram",
                "stamp_code": "STAMP-KAN-SILK",
                "stamp_title": "Three-Shuttle Korvai Seal",
                "stamp_subtitle": "Kanchipuram · Loom & Sandstone",
                "emblem_type": "loom",
                "curiosity_fact": "Authentic Korvai Kanchipuram sarees require two weavers working simultaneously on a pit-loom with three shuttles to interlock body and border.",
                "hidden_gem_name": "Kailasanathar Sandstone Carvings",
                "hidden_gem_note": "Built in the late 7th–8th century CE under Pallava ruler Rajasimha, housing 58 small devotional circumambulatory shrines.",
                "quiz_question": "Why are three shuttles traditionally thrown during authentic Kanchipuram Korvai silk weaving?",
                "quiz_options": [
                    "To weave three separate narrow handkerchiefs",
                    "To tightly interlock the solid silk body with heavy contrast borders",
                    "To press clay moulds cleanly",
                    "To brew spiced temple rice",
                ],
                "quiz_correct_index": 1,
                "quiz_explanation": "Two artisans coordinate three shuttles so the border weft physically locks into the body weave without seaming.",
                "source_url": "https://search.ipindia.gov.in/GIRPublicSearch/",
            },
            {
                "place_slug": "madurai",
                "stamp_code": "STAMP-MDU-SANGAM",
                "stamp_title": "Vaigai Lotus Stamp",
                "stamp_subtitle": "Madurai · Sangam & Sungudi",
                "emblem_type": "gopuram",
                "curiosity_fact": "Tiny circular Sungudi dots are created by tying thousands of micro-knots with wax thread on fine cotton prior to sequential dye baths.",
                "hidden_gem_name": "Tirumalai Nayakkar Stucco Pillars",
                "hidden_gem_note": "A 17th-century Indo-Saracenic palace courtyard sustained by towering brick-and-lime pillars finished in gleaming shell-plaster.",
                "quiz_question": "What traditional technique produces the star-like dotted pattern on Madurai Sungudi cotton sarees?",
                "quiz_options": [
                    "Woodblock wax stamping",
                    "Hand-knotted resist tie-and-dye dots",
                    "Bronze alloy sand casting",
                    "Laser perforation",
                ],
                "quiz_correct_index": 1,
                "quiz_explanation": "Saurashtra-heritage artisans in Madurai knot tiny cotton pinches by hand before dipping cloth into natural or vat dyes.",
                "source_url": "https://en.wikipedia.org/wiki/Madurai_Sungudi",
            },
            {
                "place_slug": "aranmula",
                "stamp_code": "STAMP-ARA-MIRROR",
                "stamp_title": "Speculum Reflection Seal",
                "stamp_subtitle": "Aranmula · Pamba River Guild",
                "emblem_type": "mirror",
                "curiosity_fact": "An Aranmula Kannadi reflects images from its polished front metal surface — containing zero glass or silver coating — preventing double reflection.",
                "hidden_gem_name": "Palliyodam Boat Sheds on the Pamba",
                "hidden_gem_note": "Village river landings preserve giant carved Anjali-wood snake boats raced during Onam Uthrittathi.",
                "quiz_question": "What natural river-basin material makes Aranmula Kannadi casting moulds heat-resistant enough for molten copper-tin alloy?",
                "quiz_options": ["Alluvial Pamba river clay", "Volcanic basalt ash", "Crushed seashells only", "Teak sawdust"],
                "quiz_correct_index": 0,
                "quiz_explanation": "Pamba riverbed clay is blended with old gunny cloth and dried in sunlight to cast flawless brittle speculum blanks.",
                "source_url": "https://en.wikipedia.org/wiki/Aranmula_Kannadi",
            },
            {
                "place_slug": "kondapalli",
                "stamp_code": "STAMP-KND-QUILLA",
                "stamp_title": "Tella Poniki Craft Seal",
                "stamp_subtitle": "Kondapalli · 14th C. Hill Fort",
                "emblem_type": "fort",
                "curiosity_fact": "Kondapalli wooden toys are carved from airy Tella Poniki softwood and joined strictly with tamarind-seed paste mixed with wood dust.",
                "hidden_gem_name": "14th-Century Kondapalli Quilla Citadel",
                "hidden_gem_note": "Perched on lush Eastern Ghats ridge outcrops overlooking the Krishna basin with historic Tanisha Mahal ramparts.",
                "quiz_question": "What plant-derived binder joins separately carved limbs of traditional Kondapalli Bommallu figurines?",
                "quiz_options": ["Pine resin varnish", "Crushed tamarind-seed paste", "Synthetic epoxy", "Lead solder"],
                "quiz_correct_index": 1,
                "quiz_explanation": "Makku — a traditional paste of boiled tamarind-seed powder and fine sawdust — bonds lightweight Tella Poniki joints seamlessly.",
                "source_url": "https://en.wikipedia.org/wiki/Kondapalli_Toys",
            },
        ]
        for hl in hl_seed:
            pl = places_by_slug.get(hl["place_slug"])
            if pl:
                db.add(
                    DestinationHighlight(
                        place_id=pl.id,
                        stamp_code=hl["stamp_code"],
                        stamp_title=hl["stamp_title"],
                        stamp_subtitle=hl["stamp_subtitle"],
                        emblem_type=hl["emblem_type"],
                        curiosity_fact=hl["curiosity_fact"],
                        hidden_gem_name=hl["hidden_gem_name"],
                        hidden_gem_note=hl["hidden_gem_note"],
                        quiz_question=hl["quiz_question"],
                        quiz_options_json=json.dumps(hl["quiz_options"]),
                        quiz_correct_index=hl["quiz_correct_index"],
                        quiz_explanation=hl["quiz_explanation"],
                        source_url=hl["source_url"],
                    )
                )

    db.commit()
    seed_tn_gi_74(db)
    seed_voyage_expanded(db)
