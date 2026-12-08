import io
import pyotp


def login_as(client, email: str, password: str) -> dict:
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_health_and_seed_public_discovery(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    hall = client.get("/api/v1/discovery/hall")
    assert hall.status_code == 200
    data = hall.json()
    assert data["featured_discovery"] is not None
    assert len(data["recent_cultural_records"]) >= 4
    assert len(data["skills_showcase"]) >= 3
    assert len(data["heritage_locations"]) >= 2


def test_registration_onboarding_mfa_and_session_revocation(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "new.archivist@example.org",
            "password": "StrongPassword!99",
            "display_name": "Aarav Archivist",
            "preferred_language": "ta",
            "onboarding_path": "contribute",
        },
    )
    assert reg.status_code == 201, reg.text
    token = reg.json()["access_token"]
    assert reg.json()["user"]["role"] == "contributor"

    onb = client.put(
        "/api/v1/auth/onboarding",
        headers=auth_headers(token),
        json={
            "interests": ["Handloom and textiles", "Pottery"],
            "preferred_categories": ["CultureGraph", "SkillFossil"],
            "region": "Madurai",
            "onboarding_completed": True,
        },
    )
    assert onb.status_code == 200
    assert onb.json()["profile"]["onboarding_completed"] is True

    # Setup & Enable MFA
    setup = client.post("/api/v1/auth/mfa/setup", headers=auth_headers(token))
    assert setup.status_code == 200
    secret = setup.json()["secret"]
    code = pyotp.TOTP(secret).now()
    enable = client.post("/api/v1/auth/mfa/enable", headers=auth_headers(token), json={"code": code})
    assert enable.status_code == 200
    assert enable.json()["mfa_enabled"] is True

    # Login without MFA code must be rejected
    fail_login = client.post(
        "/api/v1/auth/login",
        json={"email": "new.archivist@example.org", "password": "StrongPassword!99"},
    )
    assert fail_login.status_code == 401

    # Login with valid MFA code succeeds
    ok_login = client.post(
        "/api/v1/auth/login",
        json={"email": "new.archivist@example.org", "password": "StrongPassword!99", "mfa_code": pyotp.TOTP(secret).now()},
    )
    assert ok_login.status_code == 200

    # Logout revokes session
    out = client.post("/api/v1/auth/logout", headers=auth_headers(token))
    assert out.status_code == 200
    me_after = client.get("/api/v1/auth/me", headers=auth_headers(token))
    assert me_after.status_code == 401


def test_rbac_blocks_non_admin_from_admin_endpoints(client):
    exp = login_as(client, "explorer@heritage.example.org", "ArchiveExplorer!2026")
    r = client.get("/api/v1/admin/overview", headers=auth_headers(exp["access_token"]))
    assert r.status_code == 403

    adm = login_as(client, "admin@heritage.example.org", "ArchiveAdmin!2026")
    r2 = client.get("/api/v1/admin/overview", headers=auth_headers(adm["access_token"]))
    assert r2.status_code == 200
    assert r2.json()["counts"]["cultural_records"] >= 4


def test_echo_archive_upload_semantic_search_and_strict_privacy(client):
    user_a = login_as(client, "explorer@heritage.example.org", "ArchiveExplorer!2026")
    user_b = login_as(client, "keeper@heritage.example.org", "ArchiveKeeper!2026")

    # Upload private document to User A's EchoArchive
    content = b"Grandfather discussed traditional paddy irrigation and monsoon water channels in Thanjavur."
    up = client.post(
        "/api/v1/echo/upload",
        headers=auth_headers(user_a["access_token"]),
        files={"file": ("farming_notes.txt", io.BytesIO(content), "text/plain")},
        data={
            "title": "Grandfather Farming Diary",
            "description": "Recorded memory about seasonal paddy farming",
            "personal_collection": "Family Archive",
            "location_label": "Thanjavur",
            "topics": "farming, irrigation",
        },
    )
    assert up.status_code == 201, up.text
    mem_id = up.json()["id"]
    signed_url = up.json()["asset"]["signed_url"]

    # Signed URL serves file cleanly; tampered URL is rejected
    media_resp = client.get(signed_url)
    assert media_resp.status_code == 200
    assert b"paddy irrigation" in media_resp.content
    tampered = client.get(signed_url[:-4] + "0000")
    assert tampered.status_code == 403

    # User A finds it in EchoArchive search AND Universal Search
    echo_search_a = client.get("/api/v1/echo/search?q=grandfather+farming", headers=auth_headers(user_a["access_token"]))
    assert echo_search_a.status_code == 200
    assert len(echo_search_a.json()["results"]) >= 1

    # User B MUST NOT see User A's private EchoArchive memory in Echo search OR Universal Search
    echo_search_b = client.get("/api/v1/echo/search?q=grandfather+farming", headers=auth_headers(user_b["access_token"]))
    assert echo_search_b.status_code == 200
    assert len(echo_search_b.json()["results"]) == 0

    univ_b = client.get("/api/v1/discovery/search?q=paddy+irrigation", headers=auth_headers(user_b["access_token"]))
    assert univ_b.status_code == 200
    assert all(res["module"] != "echo" for res in univ_b.json()["results"])

    # Owner deletes memory
    dele = client.delete(f"/api/v1/echo/memories/{mem_id}", headers=auth_headers(user_a["access_token"]))
    assert dele.status_code == 200


def test_culture_graph_provenance_and_comparison(client):
    graph = client.get("/api/v1/culture/graph")
    assert graph.status_code == 200
    gdata = graph.json()
    assert len(gdata["nodes"]) >= 6
    assert len(gdata["edges"]) >= 5
    # Verify every relationship preserves provenance metadata
    assert all("verification_label" in e for e in gdata["edges"])

    recs = client.get("/api/v1/culture/records").json()["items"]
    cmp_resp = client.get(f"/api/v1/culture/compare?ids={recs[0]['id']},{recs[1]['id']}")
    assert cmp_resp.status_code == 200
    assert "do not imply shared historical origin" in cmp_resp.json()["comparison"]["epistemic_note"]


def test_memory_bridge_interview_consent_and_grounded_qa(client):
    keeper = login_as(client, "keeper@heritage.example.org", "ArchiveKeeper!2026")
    keepers = client.get("/api/v1/memory-bridge/keepers").json()["items"]
    demo_keeper = keepers[0]

    # Ask the Knowledge Keeper grounded question
    ask = client.post(
        f"/api/v1/memory-bridge/keepers/{demo_keeper['id']}/ask",
        json={"question": "What did the weaver explain about Korvai three shuttles and drying mulberry silk?"},
    )
    assert ask.status_code == 200
    assert ask.json()["answered"] is True
    assert len(ask.json()["citations"]) >= 1

    # Question outside approved interviews refuses to fabricate
    ask_missing = client.post(
        f"/api/v1/memory-bridge/keepers/{demo_keeper['id']}/ask",
        json={"question": "What did they say about orbital spacecraft metallurgy?"},
    )
    assert ask_missing.status_code == 200
    assert ask_missing.json()["answered"] is False

    # Create interview with AI processing disabled and verify extraction is blocked by consent
    iv = client.post(
        "/api/v1/memory-bridge/interviews",
        headers=auth_headers(keeper["access_token"]),
        json={
            "keeper_id": demo_keeper["id"],
            "title": "Private Dyeing Memory",
            "category": "Traditional practices",
            "allow_ai_processing": False,
            "allow_public_publication": False,
        },
    )
    assert iv.status_code == 201
    iv_id = iv.json()["id"]
    ext = client.post(f"/api/v1/memory-bridge/interviews/{iv_id}/extract", headers=auth_headers(keeper["access_token"]))
    assert ext.status_code == 403


def test_skill_fossil_radar_and_training_workflow(client):
    radar = client.get("/api/v1/skills/radar")
    assert radar.status_code == 200
    assert "methodology_note" in radar.json()
    assert len(radar.json()["items"]) >= 3

    exp = login_as(client, "explorer@heritage.example.org", "ArchiveExplorer!2026")
    keeper = login_as(client, "keeper@heritage.example.org", "ArchiveKeeper!2026")

    skills = client.get("/api/v1/skills").json()["items"]
    pracs = client.get("/api/v1/skills/practitioners").json()["items"]
    req = client.post(
        "/api/v1/skills/training/requests",
        headers=auth_headers(exp["access_token"]),
        json={
            "skill_id": skills[0]["id"],
            "practitioner_id": pracs[0]["id"],
            "request_type": "apprenticeship_inquiry",
            "message": "I would like to learn foundational bobbin winding and loom preparation.",
        },
    )
    assert req.status_code == 201
    req_id = req.json()["id"]

    dec = client.put(
        f"/api/v1/skills/training/requests/{req_id}",
        headers=auth_headers(keeper["access_token"]),
        json={"status": "Accepted", "practitioner_reply": "Welcome to attend next month's workshop orientation."},
    )
    assert dec.status_code == 200
    assert dec.json()["status"] == "Accepted"


def test_heritage_ar_time_travel_and_admin_review_workflow(client):
    sites = client.get("/api/v1/heritage/sites").json()["items"]
    assert len(sites) >= 2
    briha = next(s for s in sites if "Brihadeeswarar" in s["name"])
    assert briha["ar_architecture"]["camera_ar_live"] is False
    assert len(briha["reconstruction_layers"]) >= 3

    exp = login_as(client, "explorer@heritage.example.org", "ArchiveExplorer!2026")
    rev = login_as(client, "reviewer@heritage.example.org", "ArchiveReviewer!2026")

    contrib = client.post(
        "/api/v1/contributions",
        headers=auth_headers(exp["access_token"]),
        json={
            "module": "culture",
            "title": "Chettinad Palm-Leaf Basketry Note",
            "summary": "Field observation of palm-leaf weaving techniques in Karaikudi.",
            "attribution_name": "Archival Explorer",
            "allow_public_publication": True,
        },
    )
    assert contrib.status_code == 201
    cid = contrib.json()["id"]

    review = client.post(
        f"/api/v1/admin/contributions/{cid}/review",
        headers=auth_headers(rev["access_token"]),
        json={
            "status": "Approved",
            "verification_label": "Community Contribution",
            "notes": "Clear attribution and consent verified.",
            "source_verified": False,
            "consent_verified": True,
        },
    )
    assert review.status_code == 200
    assert review.json()["status"] == "Approved"

    logs = client.get("/api/v1/admin/audit-logs", headers=auth_headers(rev["access_token"]))
    assert logs.status_code == 200
    assert len(logs.json()["items"]) >= 1
