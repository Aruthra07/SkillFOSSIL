import json
from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session

from app.core.bootstrap import (
    bootstrap_admin_user,
    ensure_roles_and_permissions,
    ensure_system_provenance_curator,
)
from app.core.config import settings
from app.core.rbac import RoleName
from app.core.security import hash_password
from app.integrations.vector_store import vector_store
from app.models.auth import Permission, Profile, Role, User
from app.models.culture import CulturalRecord, Place
from app.models.heritage_ar import HeritageSite, HeritageTrail, HeritageTrailStop, HistoricalObject
from app.models.knowledge import Collection, CollectionItem, KnowledgeNode, KnowledgeRelationship
from app.models.memory_bridge import Interview, InterviewSegment, KnowledgeKeeper
from app.models.provenance import ConsentRecord, Source
from app.models.skill_fossil import Practitioner, Skill, SkillDocumentation
from app.seed.seed_phase2 import seed_phase2


def seed_archive(db: Session, *, is_production: Optional[bool] = None) -> None:
    try:
        _seed_archive_impl(db, is_production=is_production)
    except Exception:
        db.rollback()
        raise


def _seed_archive_impl(db: Session, *, is_production: Optional[bool] = None) -> None:
    prod_mode = settings.is_production if is_production is None else is_production
    ensure_roles_and_permissions(db)

    archive_already_seeded = (
        db.query(CulturalRecord).count() > 0
        and db.query(Source).count() > 0
    )
    if archive_already_seeded:
        db.commit()
        seed_phase2(db)
        bootstrap_admin_user(db)
        return

    if prod_mode:
        # Never seed publicly known demo login accounts in production.
        # Reference showcase items are owned by an inactive system provenance account.
        curator = ensure_system_provenance_curator(db)
        admin_user = curator
        keeper_user = curator
    else:
        # Demonstration accounts for local development & automated tests
        demo_accounts = [
            ("admin@heritage.example.org", "ArchiveAdmin!2026", "admin", "Chief Archivist"),
            ("reviewer@heritage.example.org", "ArchiveReviewer!2026", "reviewer", "Editorial Reviewer"),
            ("keeper@heritage.example.org", "ArchiveKeeper!2026", "knowledge_keeper", "Demonstration Knowledge Keeper"),
            ("explorer@heritage.example.org", "ArchiveExplorer!2026", "explorer", "Archival Explorer"),
        ]
        users_by_role = {}
        for email, pw, role, display_name in demo_accounts:
            existing = db.query(User).filter(User.email == email).first()
            if existing:
                users_by_role[role] = existing
                continue
            u = User(
                email=email,
                password_hash=hash_password(pw),
                role=role,
                is_verified=True,
                is_active=True,
            )
            db.add(u)
            db.flush()
            db.add(
                Profile(
                    user_id=u.id,
                    display_name=display_name,
                    preferred_language="en",
                    interests_json=json.dumps(["Handloom and textiles", "Traditional architecture", "Pottery"]),
                    preferred_categories_json=json.dumps(["CultureGraph", "SkillFossil", "HeritageAR"]),
                    onboarding_path="contribute" if role in ("admin", "reviewer", "knowledge_keeper") else "explore",
                    onboarding_completed=True,
                    region="South India",
                )
            )
            users_by_role[role] = u

        admin_user = users_by_role["admin"]
        keeper_user = users_by_role["knowledge_keeper"]

    # Verified archival reference records (clearly marked as demonstration summaries)
    src_chola = Source(
        title="Great Living Chola Temples — Brihadeeswarar Temple at Thanjavur (Public UNESCO WHC Dossier Summary)",
        author="Archaeological Survey of India / UNESCO World Heritage Centre",
        institution="UNESCO World Heritage Centre",
        publication_date="1987 / 2004",
        source_type="Government archive",
        url_or_identifier="https://whc.unesco.org/en/list/250/",
        attribution="Public heritage dossier summary (demonstration archival citation).",
        verification_status="Verified Record",
        is_demonstration=True,
        created_by=admin_user.id,
    )
    src_gi = Source(
        title="Geographical Indications Registry of India — Kanchipuram Silk, Aranmula Kannadi & Kondapalli Toys",
        author="Office of the Controller General of Patents, Designs & Trade Marks",
        institution="Geographical Indications Registry, Chennai",
        publication_date="2005–2010",
        source_type="Government archive",
        url_or_identifier="https://ipindia.gov.in/",
        attribution="Public GI registry reference summary (demonstration archival citation).",
        verification_status="Verified Record",
        is_demonstration=True,
        created_by=admin_user.id,
    )
    src_oral = Source(
        title="Demonstration Oral-History Recording — Korvai Silk Weaving Practice",
        author="Living Heritage Archive Editorial Team (Demonstration Entry)",
        institution="The Living Heritage Archive",
        publication_date="2026",
        source_type="Oral history",
        attribution="Illustrative demonstration oral-history transcript; replace with field-recorded interviews.",
        verification_status="Oral History",
        is_demonstration=True,
        created_by=keeper_user.id,
    )
    db.add_all([src_chola, src_gi, src_oral])
    db.flush()

    # Places
    p_kanchi = Place(
        name="Kanchipuram",
        region="Tamil Nadu",
        latitude=12.8342,
        longitude=79.7036,
        is_approximate_location=True,
        description="Historic temple and handloom weaving town in northern Tamil Nadu.",
    )
    p_thanjavur = Place(
        name="Thanjavur",
        region="Tamil Nadu",
        latitude=10.7828,
        longitude=79.1318,
        is_approximate_location=False,
        description="Heartland of the Chola dynasty and home to the Brihadeeswarar Temple.",
    )
    p_aranmula = Place(
        name="Aranmula",
        region="Kerala",
        latitude=9.3275,
        longitude=76.6889,
        is_approximate_location=True,
        description="Riverbank settlement in Pathanamthitta district known for Aranmula Kannadi metal mirrors.",
    )
    p_athangudi = Place(
        name="Athangudi (Chettinad)",
        region="Tamil Nadu",
        latitude=10.1566,
        longitude=78.8037,
        is_approximate_location=True,
        description="Village in Sivaganga district known for handmade patterned cement-terracotta floor tiles.",
    )
    p_kondapalli = Place(
        name="Kondapalli",
        region="Andhra Pradesh",
        latitude=16.6186,
        longitude=80.5382,
        is_approximate_location=True,
        description="Town near Vijayawada noted for traditional softwood toy carving.",
    )
    db.add_all([p_kanchi, p_thanjavur, p_aranmula, p_athangudi, p_kondapalli])
    db.flush()

    # Cultural Records (CultureGraph)
    cr_kanchi = CulturalRecord(
        slug="kanchipuram-handloom-silk",
        name="Kanchipuram Handloom Silk Weaving",
        category="Handloom and textiles",
        region="Kanchipuram, Tamil Nadu",
        language="Tamil",
        description=(
            "Traditional mulberry silk handloom weaving distinguished by interlocking weft joins (Korvai) "
            "between body and contrast border, woven with three shuttles and silk-wrapped silver-gilt zari."
        ),
        historical_context=(
            "Silk weaving in Kanchipuram flourished alongside temple patronage and regional guild communities "
            "in Tamil Nadu, with GI recognition established in 2005."
        ),
        date_precision="approximate",
        period_label="Early modern to contemporary continuity (exact medieval origins debated)",
        start_year=1600,
        materials_json=json.dumps(["Mulberry Silk", "Silver-Gilt Zari", "Natural & Mineral Dyes"]),
        techniques_json=json.dumps(["Korvai Three-Shuttle Interlock", "Petni Border Attachment", "Adai Jacquard Drafting"]),
        communities_json=json.dumps(["Kanchipuram Handloom Weaving Guilds"]),
        people_json=json.dumps(["Master Weavers & Pit-Loom Artisans"]),
        place_id=p_kanchi.id,
        verification_status="Verified Record",
        review_status="Published",
        is_demonstration=True,
        contributor_id=admin_user.id,
        source_id=src_gi.id,
    )
    cr_athangudi = CulturalRecord(
        slug="athangudi-handmade-tiles",
        name="Athangudi Handmade Terracotta-Cement Tiles",
        category="Traditional crafts",
        region="Chettinad, Tamil Nadu",
        language="Tamil",
        description=(
            "Sun-dried and water-cured architectural floor tiles crafted by pouring mineral-oxide pigments, "
            "local sand, and white cement into brass stencils over polished glass plates."
        ),
        historical_context="Developed alongside 19th- and early 20th-century Chettinad merchant mansions.",
        date_precision="range",
        period_label="Late 19th century CE – Present",
        start_year=1880,
        materials_json=json.dumps(["Local River Sand", "White Cement", "Mineral Oxide Pigments", "Glass Mould Plates"]),
        techniques_json=json.dumps(["Brass Stencil Pigment Pouring", "Water Immersion Curing"]),
        communities_json=json.dumps(["Athangudi Tile Artisans"]),
        place_id=p_athangudi.id,
        verification_status="Verified Record",
        review_status="Published",
        is_demonstration=True,
        contributor_id=admin_user.id,
        source_id=src_gi.id,
    )
    cr_aranmula = CulturalRecord(
        slug="aranmula-kannadi-metal-mirror",
        name="Aranmula Kannadi Metal-Alloy Mirror Tradition",
        category="Traditional crafts",
        region="Aranmula, Kerala",
        language="Malayalam",
        description=(
            "Front-surface reflective mirrors cast from a specialized copper-tin speculum bronze alloy "
            "and hand-polished without glass or silver backing."
        ),
        historical_context="Associated with traditional metalcraft lineages of Aranmula and protected as a Kerala GI craft.",
        date_precision="unknown",
        period_label="Traditional lineage; earliest exact origin year unverified in archive",
        materials_json=json.dumps(["Copper", "Tin", "Clay Moulds", "Polishing Oil"]),
        techniques_json=json.dumps(["Lost-Wax & Clay Mould Casting", "Hand-Lapping Speculum Polish"]),
        communities_json=json.dumps(["Aranmula Vishwakarma Metalcraft Families"]),
        place_id=p_aranmula.id,
        verification_status="Verified Record",
        review_status="Published",
        is_demonstration=True,
        contributor_id=admin_user.id,
        source_id=src_gi.id,
    )
    cr_kondapalli = CulturalRecord(
        slug="kondapalli-softwood-toys",
        name="Kondapalli Tella Poniki Softwood Craft",
        category="Folk arts",
        region="Kondapalli, Andhra Pradesh",
        language="Telugu",
        description=(
            "Lightweight carved wooden figures made from Tella Poniki (Gyrocarpus jacquini) softwood, "
            "joined with tamarind-seed paste and painted with natural and mineral pigments."
        ),
        historical_context="Documented artisan craft centered in Kondapalli, Andhra Pradesh.",
        date_precision="approximate",
        period_label="c. 17th century CE – Present (approximate)",
        start_year=1650,
        materials_json=json.dumps(["Tella Poniki Softwood", "Tamarind Seed Paste", "Lime & Mineral Pigments"]),
        techniques_json=json.dumps(["Multi-Piece Carving", "Sawdust-Tamarind Jointing", "Fine Brush Painting"]),
        communities_json=json.dumps(["Aryakshatriya Woodcraft Artisans"]),
        place_id=p_kondapalli.id,
        verification_status="Verified Record",
        review_status="Published",
        is_demonstration=True,
        contributor_id=admin_user.id,
        source_id=src_gi.id,
    )
    db.add_all([cr_kanchi, cr_athangudi, cr_aranmula, cr_kondapalli])
    db.flush()

    # SkillFossil Skills & Practitioners
    sk_korvai = Skill(
        slug="korvai-three-shuttle-silk-weaving",
        name="Korvai Three-Shuttle Silk Weaving",
        category="Handloom weaving",
        region="Kanchipuram, Tamil Nadu",
        latitude=12.8342,
        longitude=79.7036,
        description=(
            "Coordinated two-person or master-assistant pit-loom technique where three shuttles interlock "
            "warp and weft threads cleanly between a solid silk body and wide contrast border."
        ),
        tools_json=json.dumps(["Throw-Shuttle Pit Loom", "Three Wooden Shuttles", "Adai Harness Frame", "Bamboo Reed"]),
        materials_json=json.dumps(["Mulberry Silk", "Silver-Gilt Zari"]),
        techniques_json=json.dumps(["Korvai Interlock", "Petni Warp Join"]),
        documentation_status="Documented",
        external_decline_evidence="Regional handloom censuses note rising age profile of master Korvai weavers and competition from powerlooms.",
        verification_status="Verified Record",
        is_demonstration=True,
        source_id=src_gi.id,
    )
    sk_aranmula = Skill(
        slug="aranmula-speculum-casting",
        name="Aranmula Speculum Alloy Mirror Polishing",
        category="Metalworking",
        region="Aranmula, Kerala",
        latitude=9.3275,
        longitude=76.6889,
        description=(
            "Precision metallurgical casting and multi-stage velvet-oil hand polishing to achieve a distortion-free "
            "front-surface mirror from brittle copper-tin bronze."
        ),
        tools_json=json.dumps(["Clay Crucible", "Two-Part Baked Clay Mould", "Wooden Polishing Frame"]),
        materials_json=json.dumps(["Copper", "Tin", "Rice Bran Clay", "Polishing Oil"]),
        techniques_json=json.dumps(["Alloy Ratio Tempering", "Progressive Abrasive Lapping"]),
        documentation_status="Needs Expanded Field Documentation",
        external_decline_evidence="Practiced by a small number of hereditary workshops in Aranmula, Kerala (GI documentation).",
        verification_status="Verified Record",
        is_demonstration=True,
        source_id=src_gi.id,
    )
    sk_athangudi = Skill(
        slug="athangudi-stencil-tile-casting",
        name="Athangudi Glass-Plate Tile Casting",
        category="Traditional crafts",
        region="Chettinad, Tamil Nadu",
        latitude=10.1566,
        longitude=78.8037,
        description="Hand-pouring mineral pigments into brass patterns over glass to produce glossy unbaked architectural tiles.",
        tools_json=json.dumps(["Brass Pattern Stencil", "Tempered Glass Base Plate", "Curing Water Tank"]),
        materials_json=json.dumps(["Local River Sand", "White Cement", "Mineral Oxide Pigments"]),
        techniques_json=json.dumps(["Wet Pigment Inlay", "21-Day Water Immersion Curing"]),
        documentation_status="Documented",
        external_decline_evidence="",
        verification_status="Verified Record",
        is_demonstration=True,
        source_id=src_gi.id,
    )
    db.add_all([sk_korvai, sk_aranmula, sk_athangudi])
    db.flush()

    pr_weaver = Practitioner(
        user_id=keeper_user.id,
        display_name="Demonstration Artisan Profile: Kanchipuram Pit-Loom Guild",
        region="Kanchipuram, Tamil Nadu",
        latitude=12.8342,
        longitude=79.7036,
        primary_skill="Korvai Three-Shuttle Silk Weaving",
        expertise_summary="Demonstration practitioner entry illustrating pit-loom Korvai weaving and Adai pattern drafting.",
        years_experience=34,
        tools_json=json.dumps(["Pit Loom", "Three Shuttles", "Adai Harness"]),
        materials_json=json.dumps(["Mulberry Silk", "Zari"]),
        techniques_json=json.dumps(["Korvai", "Petni"]),
        languages_json=json.dumps(["Tamil", "English"]),
        training_available=True,
        portfolio_notes="Accepts archive apprenticeship inquiries via mediated platform requests.",
        contact_consent=False,
        contact_channel="Mediated via Archive Training Request",
        is_demonstration=True,
    )
    db.add(pr_weaver)
    db.flush()

    db.add(
        SkillDocumentation(
            skill_id=sk_korvai.id,
            practitioner_id=pr_weaver.id,
            author_id=keeper_user.id,
            title="Korvai Border Interlock Sequence (Demonstration Guide)",
            preparation_notes="Degummed mulberry silk yarn is dyed, dried in shade, and wound onto pirns before warp beaming.",
            steps_json=json.dumps([
                {"step_number": 1, "title": "Warp Tensioning & Petni Join", "instruction": "Join the contrast border warp to the body warp on the pit loom."},
                {"step_number": 2, "title": "Three-Shuttle Coordinated Throw", "instruction": "Pass the body shuttle and interlock with left and right border shuttles at every pick."},
                {"step_number": 3, "title": "Adai Motif Lifting", "instruction": "Lift pattern cords via the Adai harness to weave temple or peacock motifs in zari."},
            ]),
            common_mistakes="Uneven tension between body and border shuttles causes puckering along the interlock seam.",
            safety_considerations="Maintain ergonomic pit-loom seating height and adequate natural daylight to reduce eye strain.",
            regional_variations="Variations exist across Kanchipuram, Arni, and Thirubuvanam weaving clusters.",
            learning_requirements="Foundational bobbin winding and single-shuttle rhythm mastery prior to three-shuttle coordination.",
            review_status="Published",
        )
    )

    # MemoryBridge Knowledge Keeper & Guided Interview
    consent_demo = ConsentRecord(
        user_id=keeper_user.id,
        subject_type="knowledge_keeper",
        subject_id="demo-keeper",
        allow_recording=True,
        allow_transcription=True,
        allow_ai_processing=True,
        allow_public_publication=True,
        allow_research_citation=True,
        allow_model_training=False,
        cultural_restriction_note="Demonstration oral-history entry; personal contact withheld.",
    )
    db.add(consent_demo)
    db.flush()

    keeper_demo = KnowledgeKeeper(
        user_id=keeper_user.id,
        display_name="Demonstration Elder Profile: Kanchipuram Silk Weaver",
        biography="Illustrative demonstration Knowledge Keeper profile showing how elder craft memories and techniques are preserved with explicit consent.",
        knowledge_areas_json=json.dumps(["Korvai Weaving", "Natural Dyeing", "Guild Oral History"]),
        languages_json=json.dumps(["Tamil", "English"]),
        region="Kanchipuram, Tamil Nadu",
        region_consent=True,
        legacy_group="Artisans",
        visibility="public",
        consent_id=consent_demo.id,
        is_demonstration=True,
    )
    db.add(keeper_demo)
    db.flush()
    consent_demo.subject_id = keeper_demo.id

    iv_demo = Interview(
        keeper_id=keeper_demo.id,
        interviewer_id=admin_user.id,
        title="Rhythm of the Three Shuttles (Demonstration Oral History)",
        category="Work and craftsmanship",
        language="Tamil / English",
        status="Published",
        visibility="public",
        recorded_at=datetime(2026, 1, 15, tzinfo=timezone.utc),
        interviewer_notes="Demonstration interview illustrating timestamped passage retrieval.",
        ai_summary="[AI-Assisted Extractive Summary] Describes three-shuttle Korvai coordination, shade drying of dyed silk, and passing loom rhythm to apprentices.",
        extracted_knowledge_json=json.dumps({
            "ai_assisted": True,
            "mode": "demonstration_summary",
            "topics": ["Korvai", "Silk Dyeing", "Apprenticeship"],
            "skills": ["Korvai Three-Shuttle Silk Weaving"],
            "places": ["Kanchipuram"],
        }),
        consent_id=consent_demo.id,
        is_demonstration=True,
    )
    db.add(iv_demo)
    db.flush()

    seg1 = InterviewSegment(
        interview_id=iv_demo.id,
        segment_order=1,
        prompt_question="How did you learn the rhythm of working with three shuttles on a Korvai loom?",
        response_text="Learning Korvai starts with listening before weaving. Two people sit at the loom so the border shuttle and body shuttle lock together cleanly at every throw.",
        start_sec=12.0,
        end_sec=48.0,
        topics_json=json.dumps(["Korvai", "Apprenticeship"]),
    )
    seg2 = InterviewSegment(
        interview_id=iv_demo.id,
        segment_order=2,
        prompt_question="How are silk threads prepared before they reach the loom?",
        response_text="After degumming and dyeing, the mulberry silk hanks are dried in shade rather than harsh sun so the fibre retains strength and sheen.",
        start_sec=50.0,
        end_sec=92.0,
        topics_json=json.dumps(["Mulberry Silk", "Preparation"]),
    )
    db.add_all([seg1, seg2])

    # HeritageAR Sites, Objects & Trails
    site_brihadeeswarar = HeritageSite(
        slug="brihadeeswarar-temple-thanjavur",
        name="Brihadeeswarar Temple (Rajarajesvaram), Thanjavur",
        site_type="Temples and architecture",
        region="Thanjavur, Tamil Nadu",
        latitude=10.7828,
        longitude=79.1318,
        historical_period="Chola Dynasty, consecrated c. 1010 CE",
        date_precision="verified",
        architectural_details=(
            "Built predominantly of granite under Rajaraja Chola I, featuring an approximately 66-metre stepped pyramidal "
            "vimana, circumambulatory corridor with Chola frescoes, and extensive Tamil inscriptions on the plinth."
        ),
        documented_history=(
            "Consecrated around 1010 CE as Rajarajesvaram, the temple complex documents temple administration, "
            "music, dance, bronzes, and textile/land endowments across surviving stone inscriptions."
        ),
        inscriptions_json=json.dumps([
            {
                "title": "Plinth Inscriptions of Rajaraja I",
                "script": "Tamil & Grantha",
                "summary": "Records royal endowments, temple musicians, dancers, metal weights, and administrative regulations.",
                "verification": "Verified Record",
            }
        ]),
        related_traditions_json=json.dumps(["Chola Bronze Casting", "Temple Textile Endowments", "Bharatanatyam / Sadir Heritage"]),
        timeline_events_json=json.dumps([
            {"year": 1010, "period": "c. 1010 CE", "title": "Consecration of Rajarajesvaram Vimana", "precision": "verified"},
            {"year": 1600, "period": "16th–17th Century CE", "title": "Nayak-period pillared mandapas and mural overpainting", "precision": "approximate"},
            {"year": 1987, "period": "1987 CE", "title": "Inscribed on UNESCO World Heritage List", "precision": "verified"},
        ]),
        reconstruction_layers_json=json.dumps([
            {"layer_name": "Granite Vimana & Plinth Inscriptions", "epistemic_category": "Verified historical evidence", "description": "Surviving 11th-century granite masonry and epigraphy."},
            {"layer_name": "Original Timber & Lime Processional Pavilions", "epistemic_category": "Archaeological interpretation", "description": "Inferred spatial layout around surviving stone foundations."},
            {"layer_name": "Painted Polychrome Stucco Appearance", "epistemic_category": "Artistic reconstruction", "description": "Visual hypothesis based on mineral pigment traces in protected recesses."},
            {"layer_name": "Exact Capstone Hoisting Ramp Geometry", "epistemic_category": "Uncertain details", "description": "Multiple engineering hypotheses exist; exact ramp route is unverified."},
        ]),
        model_3d_config_json=json.dumps({
            "preset": "vimana_sanctum",
            "annotations": [
                {"id": "vimana", "label": "Stepped Granite Vimana (~66m)", "position": [0, 2.2, 0], "note": "Hollow-core stepped granite tower capped by an octagonal sikhara."},
                {"id": "plinth", "label": "Epigraphic Granite Plinth", "position": [1.4, -0.6, 1.2], "note": "Carved Tamil inscriptions recording endowments and artisans."},
                {"id": "mandapa", "label": "Pillared Assembly Mandapa", "position": [0, 0.2, 2.2], "note": "Axial approach hall leading toward the sanctum."},
            ],
        }),
        audio_narration_text="Welcome to Rajarajesvaram in Thanjavur, consecrated around 1010 CE under Rajaraja Chola I. Its granite plinth preserves one of South Asia's most detailed epigraphic records of temple artisans, weavers, and musicians.",
        ar_readiness_status="architecture_ready_not_deployed",
        research_notes="3D inspection active in-browser; AR geospatial anchor coordinates prepared for future mobile ARCore/Unity companion.",
        verification_status="Verified Record",
        is_demonstration=True,
        source_id=src_chola.id,
    )
    site_kanchi = HeritageSite(
        slug="kanchipuram-weaver-quarters-and-temples",
        name="Kanchipuram Temple & Handloom Cultural Landscape",
        site_type="Cultural landscapes",
        region="Kanchipuram, Tamil Nadu",
        latitude=12.8342,
        longitude=79.7036,
        historical_period="Pallava to Vijayanagara & Modern Weaving Continuity",
        date_precision="range",
        architectural_details="Sandstone and granite temple complexes interwoven with historic streetscapes of weaver pit-loom workshops.",
        documented_history="Kanchipuram served as a major textile and scholarly center across Pallava, Chola, and Vijayanagara periods.",
        inscriptions_json=json.dumps([
            {"title": "Regional Guild & Loom Tax Inscriptions", "script": "Tamil", "summary": "References weaving looms and temple textile contributions in historical Kanchipuram.", "verification": "Verified Record"}
        ]),
        related_traditions_json=json.dumps(["Kanchipuram Handloom Silk Weaving"]),
        timeline_events_json=json.dumps([
            {"year": 700, "period": "c. 700–728 CE", "title": "Kailasanatha sandstone temple construction (Pallava)", "precision": "approximate"},
            {"year": 2005, "period": "2005 CE", "title": "Geographical Indication registration for Kanchipuram Silk", "precision": "verified"},
        ]),
        reconstruction_layers_json=json.dumps([
            {"layer_name": "Surviving Temple Architecture", "epistemic_category": "Verified historical evidence", "description": "Extant Pallava and Chola temple structures."},
            {"layer_name": "Historic Guild Street Alignment", "epistemic_category": "Archaeological interpretation", "description": "Continuity of weaver quarters radiating around temple precincts."},
        ]),
        model_3d_config_json=json.dumps({
            "preset": "courtyard_mandapa",
            "annotations": [
                {"id": "sanctum", "label": "Sandstone Temple Core", "position": [0, 1.0, 0], "note": "Early Dravidian sandstone architecture."},
                {"id": "loom_quarter", "label": "Artisan Street Axis", "position": [1.8, -0.5, 1.5], "note": "Historic spatial relationship between temple guilds and weavers."},
            ],
        }),
        audio_narration_text="Kanchipuram illustrates how sacred architecture and living handloom craft co-existed across centuries.",
        verification_status="Verified Record",
        is_demonstration=True,
        source_id=src_gi.id,
    )
    db.add_all([site_brihadeeswarar, site_kanchi])
    db.flush()

    db.add(
        HistoricalObject(
            site_id=site_brihadeeswarar.id,
            name="Chola Plinth Epigraphic Panel (Archival Reference)",
            object_type="Inscription",
            period_label="c. 1010 CE",
            material="Granite",
            description="Monumental Tamil and Grantha inscriptions documenting temple personnel, endowments, and craft guilds.",
            provenance_note="In situ on the adhishthana plinth of Brihadeeswarar Temple, Thanjavur.",
            verification_status="Verified Record",
            is_demonstration=True,
            source_id=src_chola.id,
        )
    )

    trail = HeritageTrail(
        title="Tamil Nadu Craft & Stone Heritage Trail (Demonstration Route)",
        region="Tamil Nadu",
        description="Connects Kanchipuram's living silk-weaving quarters with Chola stone architecture in Thanjavur.",
        estimated_duration_hours=4.5,
        creator_id=admin_user.id,
        is_demonstration=True,
    )
    db.add(trail)
    db.flush()
    db.add_all([
        HeritageTrailStop(
            trail_id=trail.id,
            site_id=site_kanchi.id,
            stop_order=1,
            audio_guide_script="Stop 1: Begin in Kanchipuram's weaving landscape to observe Korvai three-shuttle silk production.",
            stop_note="Connects CultureGraph & SkillFossil weaving records.",
        ),
        HeritageTrailStop(
            trail_id=trail.id,
            site_id=site_brihadeeswarar.id,
            stop_order=2,
            audio_guide_script="Stop 2: Examine the Thanjavur plinth inscriptions recording historical temple artisans and textile gifts.",
            stop_note="Explore the 3D Vimana model and Time Travel evidence layers.",
        ),
    ])

    # Cross-Project Unified Knowledge Graph Nodes & Provenanced Relationships
    n_keeper = KnowledgeNode(node_type="Artisan", module="memory_bridge", ref_id=keeper_demo.id, label="Kanchipuram Silk Weaver (Oral History)", region="Kanchipuram, Tamil Nadu", summary="Knowledge Keeper interviewed in MemoryBridge")
    n_skill = KnowledgeNode(node_type="Skill", module="skill", ref_id=sk_korvai.id, label="Korvai Three-Shuttle Silk Weaving", region="Kanchipuram, Tamil Nadu", summary="Documented skill in SkillFossil")
    n_culture = KnowledgeNode(node_type="Tradition", module="culture", ref_id=cr_kanchi.id, label="Kanchipuram Handloom Silk Tradition", region="Kanchipuram, Tamil Nadu", summary="Cultural practice in CultureGraph")
    n_material_silk = KnowledgeNode(node_type="Material", module="culture", label="Mulberry Silk & Silver-Gilt Zari", region="Tamil Nadu", summary="Primary woven materials")
    n_region_tn = KnowledgeNode(node_type="Region", module="culture", label="Kanchipuram & Cauvery Delta, Tamil Nadu", region="Tamil Nadu", summary="Historical textile and temple patronage region")
    n_site = KnowledgeNode(node_type="HeritageSite", module="heritage", ref_id=site_brihadeeswarar.id, label="Brihadeeswarar Temple, Thanjavur", region="Thanjavur, Tamil Nadu", summary="Chola monument documenting artisan & textile patronage")
    n_athangudi = KnowledgeNode(node_type="Tradition", module="culture", ref_id=cr_athangudi.id, label="Athangudi Handmade Tiles", region="Chettinad, Tamil Nadu", summary="Handmade mineral-oxide cement floor tiles")
    n_aranmula = KnowledgeNode(node_type="Skill", module="skill", ref_id=sk_aranmula.id, label="Aranmula Kannadi Metal Mirror", region="Aranmula, Kerala", summary="Speculum bronze front-surface mirror craft")
    db.add_all([n_keeper, n_skill, n_culture, n_material_silk, n_region_tn, n_site, n_athangudi, n_aranmula])
    db.flush()

    edges = [
        (n_keeper.id, n_skill.id, "DOCUMENTS_SKILL", "MemoryBridge interview documents Korvai weaving practice", src_oral.id, "Oral History"),
        (n_skill.id, n_culture.id, "PART_OF_TRADITION", "Korvai technique is foundational to Kanchipuram silk weaving", src_gi.id, "Verified Record"),
        (n_culture.id, n_material_silk.id, "USES_MATERIAL", "Traditional weaving relies on degummed mulberry silk and zari", src_gi.id, "Verified Record"),
        (n_culture.id, n_region_tn.id, "PRACTICED_IN", "Practiced across Kanchipuram weaving clusters", src_gi.id, "Verified Record"),
        (n_site.id, n_region_tn.id, "LOCATED_IN", "Monumental Chola center within Tamil Nadu heritage corridor", src_chola.id, "Verified Record"),
        (n_athangudi.id, n_region_tn.id, "PRACTICED_IN", "Chettinad architectural craft tradition in Tamil Nadu", src_gi.id, "Verified Record"),
    ]
    for src_id_n, tgt_id_n, rtype, desc, p_src, v_label in edges:
        db.add(
            KnowledgeRelationship(
                source_node_id=src_id_n,
                target_node_id=tgt_id_n,
                relationship_type=rtype,
                description=desc,
                source_id=p_src,
                verification_label=v_label,
                created_by=admin_user.id,
            )
        )

    # Curated Featured Digital Museum Exhibition
    exhibition = Collection(
        owner_id=admin_user.id,
        title="Threads, Stone & Living Memory: South Indian Craft Corridors",
        description="A cross-module digital exhibition uniting oral histories, handloom techniques, metalcraft, and Chola stone epigraphy.",
        collection_kind="exhibition",
        visibility="public",
        is_exhibition=True,
        curator_name="The Living Heritage Archive Curatorial Desk (Demonstration)",
        exhibition_theme="parchment",
        notes="Demonstrates Digital Museum Builder combining records from CultureGraph, SkillFossil, MemoryBridge, and HeritageAR.",
    )
    db.add(exhibition)
    db.flush()
    db.add_all([
        CollectionItem(collection_id=exhibition.id, module="culture", item_id=cr_kanchi.id, title=cr_kanchi.name, curator_note="Anchored by three-shuttle Korvai weaving.", sort_order=1),
        CollectionItem(collection_id=exhibition.id, module="memory_bridge", item_id=iv_demo.id, title=iv_demo.title, curator_note="Listen to the artisan's oral explanation of loom rhythm.", sort_order=2),
        CollectionItem(collection_id=exhibition.id, module="skill", item_id=sk_aranmula.id, title=sk_aranmula.name, curator_note="Metallurgical speculum casting in Aranmula.", sort_order=3),
        CollectionItem(collection_id=exhibition.id, module="heritage", item_id=site_brihadeeswarar.id, title=site_brihadeeswarar.name, curator_note="Epigraphic record of temple artisans and endowments.", sort_order=4),
    ])

    # Index public records in vector_store for Universal Search
    for rec in (cr_kanchi, cr_athangudi, cr_aranmula, cr_kondapalli):
        vector_store.index_chunk(
            db,
            module="culture",
            ref_id=rec.id,
            text=f"{rec.name}. {rec.category}. {rec.region}. {rec.description} {rec.historical_context}",
            visibility="public",
            metadata={"title": rec.name, "region": rec.region, "category": rec.category},
        )
    for sk in (sk_korvai, sk_aranmula, sk_athangudi):
        vector_store.index_chunk(
            db,
            module="skill",
            ref_id=sk.id,
            text=f"{sk.name}. {sk.category}. {sk.region}. {sk.description}",
            visibility="public",
            metadata={"title": sk.name, "region": sk.region, "category": sk.category},
        )
    for st in (site_brihadeeswarar, site_kanchi):
        vector_store.index_chunk(
            db,
            module="heritage",
            ref_id=st.id,
            text=f"{st.name}. {st.site_type}. {st.region}. {st.historical_period}. {st.documented_history}",
            visibility="public",
            metadata={"title": st.name, "region": st.region, "site_type": st.site_type},
        )
    vector_store.index_chunk(
        db,
        module="memory_bridge",
        ref_id=iv_demo.id,
        text=f"{iv_demo.title}. {seg1.response_text} {seg2.response_text}",
        visibility="public",
        timestamp_sec=12.0,
        metadata={"title": iv_demo.title, "keeper_id": keeper_demo.id},
    )

    db.commit()
    seed_phase2(db)
    bootstrap_admin_user(db)
