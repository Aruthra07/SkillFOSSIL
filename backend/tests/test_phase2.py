import io
import zipfile


def login_as(client, email: str, password: str) -> dict:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return r.json()


def headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_atlas_places_dossier_and_saved_places_isolation(client):
    places = client.get("/api/v1/atlas/places").json()["items"]
    assert len(places) >= 5
    kanchi = next(p for p in places if p["name"] == "Kanchipuram")

    dossier = client.get(f"/api/v1/atlas/places/{kanchi['id']}?radius_km=5").json()
    assert dossier["place"]["name"] == "Kanchipuram"
    assert len(dossier["linked_modules"]["gi_products"]) >= 1
    assert dossier["linked_modules"]["gi_products"][0]["application_number"] == "15"

    exp = login_as(client, "explorer@heritage.example.org", "ArchiveExplorer!2026")
    keeper = login_as(client, "keeper@heritage.example.org", "ArchiveKeeper!2026")

    saved = client.post(
        "/api/v1/atlas/saved",
        headers=headers(exp["access_token"]),
        json={"place_id": kanchi["id"], "personal_note": "Visit silk weaving cluster"},
    )
    assert saved.status_code == 201
    saved_id = saved.json()["saved_id"]

    exp_list = client.get("/api/v1/atlas/saved", headers=headers(exp["access_token"])).json()["items"]
    assert any(x["saved_id"] == saved_id for x in exp_list)

    # Another user must not see explorer's saved places
    keeper_list = client.get("/api/v1/atlas/saved", headers=headers(keeper["access_token"])).json()["items"]
    assert all(x["saved_id"] != saved_id for x in keeper_list)


def test_gi_explorer_filters_and_csv_import(client):
    prods = client.get("/api/v1/gi/products?state=Tamil%20Nadu").json()["items"]
    assert len(prods) >= 5
    kanchi_silk = next(p for p in prods if "Kancheepuram" in p["name"])
    assert kanchi_silk["registration"]["application_number"] == "15"
    assert kanchi_silk["registration"]["registration_date"] == "02-06-2005"

    rev = login_as(client, "reviewer@heritage.example.org", "ArchiveReviewer!2026")
    csv_body = (
        "name,application_number,state,district,category,description,applicant_name\n"
        "Salem Venpattu Silk,999,Tamil Nadu,Salem,Handloom and textiles,Test CSV import entry.,Salem Handloom Society\n"
    ).encode("utf-8")
    imp = client.post(
        "/api/v1/gi/import",
        headers=headers(rev["access_token"]),
        files={"file": ("gi_test.csv", io.BytesIO(csv_body), "text/csv")},
    )
    assert imp.status_code == 201
    assert imp.json()["imported"] == 1


def test_travel_route_gtfs_ingest_itinerary_and_honest_handoffs(client):
    route_res = client.post(
        "/api/v1/travel/route",
        json={
            "origin_lat": 13.0827,
            "origin_lng": 80.2707,
            "dest_lat": 12.8342,
            "dest_lng": 79.7036,
            "origin_label": "Chennai Central",
            "destination_label": "Kanchipuram",
            "mode": "driving",
        },
    )
    assert route_res.status_code == 200
    rdata = route_res.json()
    assert rdata["route"]["distance_km"] > 40
    ola = next(h for h in rdata["ride_handoffs"] if h["provider"] == "Ola Cabs")
    rapido = next(h for h in rdata["ride_handoffs"] if h["provider"] == "Rapido")
    assert ola["live_price_available"] is False
    assert rapido["mode"] == "website_handoff_only"

    # Ingest mini GTFS ZIP
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("agency.txt", "agency_id,agency_name,agency_url,agency_timezone\nMTC,MTC Chennai Demo GTFS,https://mtcbus.tn.gov.in,Asia/Kolkata\n")
        zf.writestr("feed_info.txt", "feed_publisher_name,feed_end_date\nCUMTA Demo,20261231\n")
        zf.writestr("stops.txt", "stop_id,stop_name,stop_lat,stop_lon\nS1,Kanchipuram Bus Terminus,12.8350,79.7040\n")
        zf.writestr("routes.txt", "route_id,route_short_name,route_long_name\nR1,578P,Chennai CMBT - Kanchipuram\n")
        zf.writestr("trips.txt", "route_id,service_id,trip_id,trip_headsign\nR1,WD,T1,Kanchipuram\n")
        zf.writestr("stop_times.txt", "trip_id,arrival_time,departure_time,stop_id,stop_sequence\nT1,09:15:00,09:20:00,S1,1\n")
    buf.seek(0)

    adm = login_as(client, "admin@heritage.example.org", "ArchiveAdmin!2026")
    gtfs_imp = client.post(
        "/api/v1/travel/gtfs/import",
        headers=headers(adm["access_token"]),
        data={"agency_code": "mtc_test_gtfs", "city": "Kanchipuram", "mode": "bus", "official_url": "https://mtcbus.tn.gov.in"},
        files={"file": ("mtc.zip", buf, "application/zip")},
    )
    assert gtfs_imp.status_code == 201
    assert gtfs_imp.json()["stops_imported"] == 1
    assert gtfs_imp.json()["schedules_imported"] == 1

    transit = client.get("/api/v1/travel/transit?lat=12.8342&lng=79.7036&radius_km=5").json()
    assert any("Kanchipuram Bus Terminus" in s["name"] for s in transit["stops"])

    # Save personal itinerary
    exp = login_as(client, "explorer@heritage.example.org", "ArchiveExplorer!2026")
    it = client.post(
        "/api/v1/travel/itineraries",
        headers=headers(exp["access_token"]),
        json={
            "title": "Chennai to Kanchipuram Craft Day Trip",
            "origin_label": "Chennai",
            "destination_label": "Kanchipuram",
            "destination_lat": 12.8342,
            "destination_lng": 79.7036,
            "distance_km": rdata["route"]["distance_km"],
            "stops": [{"name": "Kanchipuram Silk Guild", "latitude": 12.8342, "longitude": 79.7036}],
        },
    )
    assert it.status_code == 201
    its = client.get("/api/v1/travel/itineraries", headers=headers(exp["access_token"])).json()["items"]
    assert len(its) >= 1


def test_dispatch_reading_progress_preferences_and_admin_monitor(client):
    srcs = client.get("/api/v1/dispatch/sources").json()["items"]
    assert len(srcs) >= 3

    exp = login_as(client, "explorer@heritage.example.org", "ArchiveExplorer!2026")
    prefs = client.put(
        "/api/v1/preferences",
        headers=headers(exp["access_token"]),
        json={"language_code": "ta", "theme_mode": "candlelight"},
    )
    assert prefs.status_code == 200
    assert prefs.json()["language_code"] == "ta"
    assert prefs.json()["theme_mode"] == "candlelight"

    prog = client.post(
        "/api/v1/reading/progress",
        headers=headers(exp["access_token"]),
        json={"story_type": "culture", "story_id": "kanchipuram", "title": "Kanchipuram Silk", "current_page": 2, "total_pages": 4},
    )
    assert prog.status_code == 200
    assert prog.json()["current_page"] == 2

    adm = login_as(client, "admin@heritage.example.org", "ArchiveAdmin!2026")
    mon = client.get("/api/v1/admin/sources-monitor", headers=headers(adm["access_token"]))
    assert mon.status_code == 200
    assert len(mon.json()["provenance_registry"]) >= 5


def test_voyage_gamification_foods_and_travel_modes(client):
    # Public voyage overview includes verified destinations, traditional foods, and today's treasure
    ov = client.get("/api/v1/voyage/overview?lang=ta")
    assert ov.status_code == 200
    data = ov.json()
    assert len(data["destinations"]) >= 8
    assert len(data["regional_foods"]) >= 6
    assert data["todays_treasure"] is not None
    assert len(data["wheel_categories"]) == 7
    assert len(data["dial_mappings"]) == 7

    # Spinning wheel & antique rotary dial enforce strict category separation
    spin_food = client.post("/api/v1/voyage/spin", json={"category_id": "CULINARY", "lang": "ta"})
    assert spin_food.status_code == 200
    assert spin_food.json()["discovery"]["category_id"] == "CULINARY"
    assert spin_food.json()["resolved_category"] == "CULINARY"

    spin_craft = client.post("/api/v1/voyage/spin", json={"category_id": "GI_CRAFT", "lang": "en"})
    assert spin_craft.status_code == 200
    assert spin_craft.json()["discovery"]["category_id"] == "GI_CRAFT"

    # Strict dial 1..7 category mapping
    dial_expected = {1: "MONUMENT", 2: "CRAFT", 3: "CULINARY", 4: "HIDDEN_GEM", 5: "MYSTERY", 6: "EXPEDITION", 7: "TEMPLE_ART"}
    for dial_no, expected_cat in dial_expected.items():
        d_res = client.post("/api/v1/voyage/spin", json={"dial_digit": dial_no, "lang": "en"})
        assert d_res.status_code == 200
        assert d_res.json()["resolved_category"] == expected_cat
        assert d_res.json()["discovery"]["category_id"] == expected_cat

    # Atlas autocomplete resolves global & local places
    ac = client.get("/api/v1/atlas/autocomplete?q=Hampi")
    assert ac.status_code == 200
    assert any("Hampi" in item["name"] for item in ac.json()["items"])

    # Regional foods endpoint & real server pagination (Load More)
    page1 = client.get("/api/v1/travel/foods?limit=6&offset=0&lang=ta")
    assert page1.status_code == 200
    p1 = page1.json()
    assert p1["total"] >= 18
    assert len(p1["items"]) == 6
    assert p1["has_more"] is True
    assert p1["next_offset"] == 6

    foods_mdu = client.get("/api/v1/travel/foods?subregion=Madurai&limit=10&offset=0")
    assert foods_mdu.status_code == 200
    assert any("Jigarthanda" in f["name"] for f in foods_mdu.json()["items"])
    assert any("Kari Dosa" in f["name"] for f in foods_mdu.json()["items"])

    route_train = client.post(
        "/api/v1/travel/route",
        json={
            "origin_lat": 13.0827,
            "origin_lng": 80.2707,
            "dest_lat": 10.7828,
            "dest_lng": 79.1318,
            "destination_label": "Thanjavur",
            "mode": "train",
        },
    )
    assert route_train.status_code == 200
    assert "mode_advisor" in route_train.json()
    assert route_train.json()["mode_advisor"]["focus"] == "rail_corridor"

    # Authenticated stamp, quiz, and mode persistence
    exp = login_as(client, "explorer@heritage.example.org", "ArchiveExplorer!2026")
    first_place_id = data["destinations"][0]["place_id"]

    st = client.post("/api/v1/voyage/stamp", headers=headers(exp["access_token"]), json={"place_id": first_place_id})
    assert st.status_code == 200
    assert st.json()["progress"]["authenticated"] is True
    assert any(b["code"] == "first_stamp" for b in st.json()["progress"]["earned_badges"])

    qz = client.post("/api/v1/voyage/quiz", headers=headers(exp["access_token"]), json={"place_id": first_place_id, "selected_index": 0})
    assert qz.status_code == 200
    assert "explanation" in qz.json()

    tm = client.post("/api/v1/voyage/travel-mode", headers=headers(exp["access_token"]), json={"mode": "bicycle"})
    assert tm.status_code == 200
    assert tm.json()["progress"]["preferred_travel_mode"] == "bicycle"



def test_tn_gi_intelligence_and_visual_discovery(client):
    # 1. Categories & 74 Tamil Nadu GI coverage across all 5 official classes
    cat = client.get("/api/v1/gi/categories").json()
    assert cat["total_tamil_nadu"] >= 74
    for official_cat in [
        "Handicrafts",
        "Fabrics and Textiles",
        "Agricultural Products",
        "Food Stuff",
        "Manufactured Products",
    ]:
        assert official_cat in cat["categories"]
        assert cat["counts"][official_cat] >= 2

    # 2. Acceptance checks on iconic registered Tamil Nadu GIs + imagery + regional cross-links
    for slug, expected_app in [
        ("thanjavur-paintings", "47"),
        ("madurai-malli", "238"),
        ("kovilpatti-kadalai-mittai", "486"),
        ("swamimalai-bronze-icons", "64"),
        ("toda-embroidery", "135"),
        ("woraiyur-cotton-saree", "857"),
        ("kavindhapadi-nattu-sakkarai", "1052"),
    ]:
        res = client.get(f"/api/v1/gi/products/{slug}?lang=en")
        assert res.status_code == 200, slug
        d = res.json()
        assert d["is_registered"] is True, slug
        assert d["registration"]["application_number"] == expected_app
        assert d["primary_image"]["image_url"].startswith("https://")
        assert "while_you_are_here" in d

    tp = client.get("/api/v1/gi/products/thanjavur-paintings").json()
    assert len(tp["while_you_are_here"]["heritage_places"]) >= 1
    assert len(tp["while_you_are_here"]["traditional_foods"]) >= 1
    assert len(tp["while_you_are_here"]["other_gi_products"]) >= 1

    # 3. Pending / Opposed applications must NEVER falsely appear as Registered
    for pending_slug in [
        "seeraga-samba-rice",
        "thammampatti-wood-carvings",
        "thoothukudi-macaroon",
        "uthukuli-vennai",
    ]:
        pres = client.get(f"/api/v1/gi/products/{pending_slug}")
        assert pres.status_code == 200
        pd = pres.json()
        assert pd["is_registered"] is False, pending_slug
        assert pd["registration"]["is_registered"] is False
        assert pd["registration"]["registration_date"] == ""

    # 4. Typo tolerance, alternate spellings, and Tamil script search
    typo_res = client.get("/api/v1/gi/autocomplete?q=Tanjavor").json()["suggestions"]
    assert any("Thanjavur" in s["name"] for s in typo_res)

    typo_kanchi = client.get("/api/v1/gi/autocomplete?q=Kanchipurm").json()["suggestions"]
    assert any("Kancheepuram Silk" in s["name"] for s in typo_kanchi)

    tamil_res = client.get("/api/v1/gi/autocomplete", params={"q": "மதுரை"}).json()["suggestions"]
    assert any("Madurai" in s["name"] for s in tamil_res)

    # 5. Tamil & Hindi localization while retaining official English GI name
    ta_res = client.get("/api/v1/gi/products/madurai-malli?lang=ta").json()
    assert ta_res["official_name"] == "Madurai Malli (Madurai Jasmine)"
    assert "மதுரை" in ta_res["display_name"]

    # 6. Progressive Pagination (Explore More) & Map Pins
    p1 = client.get("/api/v1/gi/products?state=Tamil%20Nadu&limit=12&offset=0").json()
    p2 = client.get("/api/v1/gi/products?state=Tamil%20Nadu&limit=12&offset=12").json()
    assert len(p1["items"]) == 12
    assert len(p2["items"]) == 12
    assert p1["has_more"] is True
    assert p1["next_offset"] == 12
    assert {i["slug"] for i in p1["items"]}.isdisjoint({i["slug"] for i in p2["items"]})

    mres = client.get("/api/v1/gi/map").json()
    assert mres["total"] >= 74

    # 7. Interactive TN District dossier (e.g., Thanjavur & Tuticorin/Thoothukudi alias)
    dist_thj = client.get("/api/v1/gi/districts/Thanjavur").json()
    assert dist_thj["gi_count"] >= 9
    assert len(dist_thj["heritage_places"]) >= 1
    assert len(dist_thj["regional_foods"]) >= 1

    dist_tut = client.get("/api/v1/gi/districts/Tuticorin").json()
    assert dist_tut["gi_count"] >= 4



def test_universal_search_multimodule_and_empty_env_resilience(client, monkeypatch):
    from app.core.config import Settings, _sanitize_database_url

    # Empty Vercel environment variables must safely fall back to valid defaults
    monkeypatch.setenv("SECRET_KEY", "")
    monkeypatch.setenv("NOMINATIM_USER_AGENT", "")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "")
    s = Settings()
    assert len(s.SECRET_KEY) > 10
    assert len(s.NOMINATIM_USER_AGENT) > 5
    assert s.ACCESS_TOKEN_EXPIRE_MINUTES == 60
    assert "sqlite" in _sanitize_database_url("")

    # Universal search for "Madurai" returns GI, Atlas & Food hits accurately
    sr = client.get("/api/v1/discovery/search?q=Madurai")
    assert sr.status_code == 200
    sdata = sr.json()
    assert sdata["total"] >= 3
    modules_hit = {r["module"] for r in sdata["results"]}
    assert "gi" in modules_hit
    assert "atlas" in modules_hit
    assert "food" in modules_hit
    assert any("Madurai" in r["title"] for r in sdata["results"])
