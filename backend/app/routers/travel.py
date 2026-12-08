import json
from typing import List, Optional
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.rbac import RoleName, get_current_user, require_roles
from app.integrations.discovery_catalog import localize_food
from app.integrations.geo_service import geo_service, haversine_km
from app.integrations.gtfs_service import gtfs_service
from app.models.atlas import AccommodationRecord, CulturalPlace, NearbyPlace
from app.models.auth import User
from app.models.heritage_ar import HeritageTrail
from app.models.skill_fossil import Practitioner
from app.models.travel import ItineraryStop, TransportStop, TravelItinerary
from app.models.voyage import RegionalFood


router = APIRouter(prefix="/travel", tags=["Travel Planner, Public Transit & Stays"])


class RouteRequest(BaseModel):
    origin_lat: float
    origin_lng: float
    dest_lat: float
    dest_lng: float
    origin_label: str = "Starting Point"
    destination_label: str = "Destination"
    mode: str = "driving"  # driving, walking, cycling


class ItineraryStopInput(BaseModel):
    place_id: Optional[str] = None
    name: str
    latitude: float
    longitude: float
    stop_note: str = ""


class ItineraryCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=220)
    origin_label: str = ""
    origin_lat: Optional[float] = None
    origin_lng: Optional[float] = None
    destination_label: str
    destination_lat: float
    destination_lng: float
    travel_mode: str = "driving"
    distance_km: Optional[float] = None
    duration_minutes: Optional[float] = None
    route_provider: str = "OSRM (OpenStreetMap)"
    route_geometry: list = []
    notes: str = ""
    stops: List[ItineraryStopInput] = []


def _build_ride_handoffs(origin_lat: float, origin_lng: float, dest_lat: float, dest_lng: float, dest_label: str) -> dict:
    ola_params = {
        "lat": f"{origin_lat:.6f}",
        "lng": f"{origin_lng:.6f}",
        "drop_lat": f"{dest_lat:.6f}",
        "drop_lng": f"{dest_lng:.6f}",
        "drop_address": dest_label[:120],
        "category": "auto",
    }
    if settings.OLA_UTM_SOURCE.strip():
        ola_params["utm_source"] = settings.OLA_UTM_SOURCE.strip()
    ola_web_url = f"https://book.olacabs.com/?{urlencode(ola_params)}"
    ola_universal_url = f"https://olawebcdn.com/assets/ola-universal-link.html?{urlencode(ola_params)}"

    gmaps_url = (
        f"https://www.google.com/maps/dir/?api=1"
        f"&origin={origin_lat:.6f},{origin_lng:.6f}"
        f"&destination={dest_lat:.6f},{dest_lng:.6f}"
    )
    osm_url = (
        f"https://www.openstreetmap.org/directions?engine=fossgis_osrm_car"
        f"&route={origin_lat:.6f}%2C{origin_lng:.6f}%3B{dest_lat:.6f}%2C{dest_lng:.6f}"
    )

    return {
        "external_navigation": [
            {"provider": "Google Maps Directions", "url": gmaps_url, "kind": "external_navigation"},
            {"provider": "OpenStreetMap Directions", "url": osm_url, "kind": "external_navigation"},
        ],
        "ride_handoffs": [
            {
                "provider": "Ola Cabs",
                "mode": "deep_link" if not settings.OLA_PARTNER_TOKEN else "partner_api_configured",
                "web_url": ola_web_url,
                "universal_url": ola_universal_url,
                "live_price_available": False,
                "honest_notice": (
                    "Opens Ola web/app booking with pickup & destination coordinates. "
                    "Live fare estimates require Ola Developer Partner API credentials (OLA_PARTNER_TOKEN)."
                ),
            },
            {
                "provider": "Rapido",
                "mode": "website_handoff_only",
                "web_url": "https://www.rapido.bike/",
                "universal_url": None,
                "live_price_available": False,
                "honest_notice": (
                    "Rapido does not provide an open public consumer REST API for third-party ride booking or live ETA/price queries. "
                    "Use the official Rapido app or website directly."
                ),
            },
        ],
    }


MODE_GUIDANCE = {
    "walking": {
        "label": "Walking — The wandering explorer",
        "advice": "Ideal for historic temple precincts, guild streets, and riverside forts under ~5 km. Check shaded rest stops on the atlas.",
        "focus": "footpath_and_precinct",
    },
    "bicycle": {
        "label": "Bicycle — The free spirit",
        "advice": "Suited to flat delta roads around Thanjavur or village river lanes in Aranmula.",
        "focus": "cycling_corridor",
    },
    "bus": {
        "label": "Bus — The local traveller",
        "advice": "Shows road corridor distance plus ingested GTFS/state transport portals (MTC, CUMTA, state buses). Always confirm live bus departures at the depot.",
        "focus": "public_bus",
    },
    "train": {
        "label": "Train — The long-distance adventurer",
        "advice": "Highlights mapped railway junctions near origin & destination and links directly to official Indian Railways / NTES enquiry.",
        "focus": "rail_corridor",
    },
    "car": {
        "label": "Car — The royal road tripper",
        "advice": "Computes multi-stop highway geometry via OSRM/OpenRouteService with Ola cab web/app deep links.",
        "focus": "driving_and_cab",
    },
    "driving": {
        "label": "Car — The royal road tripper",
        "advice": "Computes multi-stop highway geometry via OSRM/OpenRouteService with Ola cab web/app deep links.",
        "focus": "driving_and_cab",
    },
    "bike": {
        "label": "Bike — The wind chaser",
        "advice": "Shows road corridor distance & maps links alongside the official Rapido portal (Rapido does not publish live fares via a public third-party API).",
        "focus": "two_wheeler",
    },
}


@router.post("/route")
def plan_route(payload: RouteRequest, db: Session = Depends(get_db)):
    route = geo_service.calculate_route(
        db,
        origin_lat=payload.origin_lat,
        origin_lng=payload.origin_lng,
        dest_lat=payload.dest_lat,
        dest_lng=payload.dest_lng,
        mode=payload.mode,
    )
    handoffs = _build_ride_handoffs(
        payload.origin_lat,
        payload.origin_lng,
        payload.dest_lat,
        payload.dest_lng,
        payload.destination_label,
    )
    rail_stations = []
    for st in db.query(TransportStop).filter(TransportStop.stop_type == "railway_station").all():
        d_dest = haversine_km(payload.dest_lat, payload.dest_lng, st.latitude, st.longitude)
        if d_dest <= 25.0:
            rail_stations.append({"name": st.name, "city": st.city, "distance_to_dest_km": d_dest, "interchange_info": st.interchange_info})
    rail_stations.sort(key=lambda x: x["distance_to_dest_km"])

    return {
        "route": route,
        "mode_advisor": MODE_GUIDANCE.get(payload.mode, MODE_GUIDANCE["car"]),
        "nearby_rail_hubs": rail_stations[:4],
        **handoffs,
    }


@router.get("/transit")
def nearby_public_transport(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(default=15.0, ge=1.0, le=50.0),
    db: Session = Depends(get_db),
):
    gtfs_data = gtfs_service.find_nearby_transit(db, lat=lat, lng=lng, radius_km=radius_km)

    # Also include mapped OSM stations around coordinates for cities without imported GTFS yet
    osm_stations = []
    for np_row in db.query(NearbyPlace).filter(NearbyPlace.category == "Public transport station").all():
        d = haversine_km(lat, lng, np_row.latitude, np_row.longitude)
        if d <= radius_km:
            osm_stations.append(
                {
                    "name": np_row.name,
                    "distance_km": d,
                    "latitude": np_row.latitude,
                    "longitude": np_row.longitude,
                    "source": np_row.data_source,
                }
            )
    osm_stations.sort(key=lambda x: x["distance_km"])

    official_portals = [
        {"name": "CUMTA (Chennai Unified Metropolitan Transport Authority)", "url": "https://opendata.cumta.org/", "region": "Chennai"},
        {"name": "Chennai Metro Rail Limited (CMRL)", "url": "https://chennaimetrorail.org/", "region": "Chennai"},
        {"name": "Metropolitan Transport Corporation (MTC Chennai)", "url": "https://mtcbus.tn.gov.in/", "region": "Chennai"},
        {"name": "Indian Railways / NTES", "url": "https://enquiry.indianrail.gov.in/", "region": "India"},
    ]

    return {
        **gtfs_data,
        "osm_mapped_stations": osm_stations[:15],
        "official_portals": official_portals,
    }


@router.post("/gtfs/import", status_code=status.HTTP_201_CREATED)
def import_gtfs_feed(
    agency_code: str = Form(...),
    city: str = Form(...),
    mode: str = Form("bus"),
    official_url: str = Form(""),
    feed_url: str = Form(""),
    file: Optional[UploadFile] = File(None),
    _reviewer: User = Depends(require_roles(RoleName.REVIEWER.value, RoleName.ADMIN.value)),
    db: Session = Depends(get_db),
):
    if file is not None:
        return gtfs_service.ingest_gtfs_zip_bytes(db, file.file.read(), agency_code, city, mode, official_url, feed_url=feed_url)
    if feed_url.strip():
        return gtfs_service.sync_from_url(db, feed_url.strip(), agency_code, city, mode, official_url)
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Provide a GTFS .zip file or feed_url.")


@router.get("/accommodations")
def find_accommodations(
    place_id: Optional[str] = None,
    stay_type: Optional[str] = None,
    max_distance_km: float = Query(default=15.0, ge=1.0, le=30.0),
    db: Session = Depends(get_db),
):
    q = db.query(AccommodationRecord).filter(AccommodationRecord.distance_km <= max_distance_km)
    if place_id:
        q = q.filter(AccommodationRecord.anchor_place_id == place_id)
    if stay_type:
        q = q.filter(AccommodationRecord.stay_type == stay_type)
    rows = q.order_by(AccommodationRecord.distance_km.asc()).limit(40).all()
    items = []
    for a in rows:
        booking_q = urlencode({"ss": f"{a.name} {a.address}".strip()})
        items.append(
            {
                "id": a.id,
                "name": a.name,
                "stay_type": a.stay_type,
                "distance_km": a.distance_km,
                "address": a.address,
                "latitude": a.latitude,
                "longitude": a.longitude,
                "website": a.website,
                "phone": a.phone,
                "accessibility_info": a.accessibility_info,
                "price_note": a.price_note,
                "availability_status": a.availability_status,
                "booking_handoff_url": f"https://www.openstreetmap.org/{a.osm_id}" if a.osm_id else f"https://www.booking.com/searchresults.html?{booking_q}",
                "external_search_url": f"https://www.booking.com/searchresults.html?{booking_q}",
                "data_source": a.data_source,
            }
        )
    return {
        "items": items,
        "honest_notice": "Listings come from OpenStreetMap Overpass data. Live room availability and nightly rates must be verified on the provider's official link.",
    }


@router.get("/experiences")
def local_experiences(
    place_id: Optional[str] = None,
    region: Optional[str] = None,
    lang: str = Query(default="en"),
    db: Session = Depends(get_db),
):
    """Experience the Place Like a Local — strictly grounded in DB SkillFossil practitioners, Heritage Trails, and OSM cultural spots."""
    practitioners = []
    pr_q = db.query(Practitioner).filter(Practitioner.visibility == "public")
    if region:
        pr_q = pr_q.filter(Practitioner.region.ilike(f"%{region}%"))
    for p in pr_q.limit(8).all():
        practitioners.append(
            {
                "id": p.id,
                "title": f"Artisan Craft: {p.primary_skill}",
                "host": p.display_name,
                "region": p.region,
                "training_available": p.training_available,
                "contact_policy": p.contact_channel,
                "href": "/skills",
                "source": "SkillFossil Archive",
            }
        )

    trails = []
    tr_q = db.query(HeritageTrail).filter(HeritageTrail.visibility == "public")
    if region:
        tr_q = tr_q.filter(HeritageTrail.region.ilike(f"%{region}%"))
    for t in tr_q.limit(6).all():
        trails.append({"id": t.id, "title": t.title, "region": t.region, "hours": t.estimated_duration_hours, "href": "/heritage", "source": "HeritageAR Trails"})

    osm_spots = []
    np_q = db.query(NearbyPlace).filter(
        NearbyPlace.category.in_(["Traditional market", "Art gallery & Cultural centre", "Museum", "Library & Archive"])
    )
    if place_id:
        np_q = np_q.filter(NearbyPlace.anchor_place_id == place_id)
    for n in np_q.order_by(NearbyPlace.distance_km.asc()).limit(12).all():
        osm_spots.append(
            {
                "id": n.id,
                "title": n.name,
                "category": n.category,
                "distance_km": n.distance_km,
                "website": n.website,
                "source": n.data_source,
            }
        )

    food_rows = []
    fq = db.query(RegionalFood)
    if place_id:
        fq = fq.filter(RegionalFood.place_id == place_id)
    elif region:
        fq = fq.filter(
            RegionalFood.district.ilike(f"%{region}%")
            | RegionalFood.state.ilike(f"%{region}%")
            | RegionalFood.cuisine_subregion.ilike(f"%{region}%")
            | RegionalFood.name.ilike(f"%{region}%")
        )
    for f in fq.limit(12).all():
        food_rows.append(localize_food(f, lang))

    return {
        "workshops_and_artisans": practitioners,
        "heritage_walks": trails,
        "local_cultural_venues": osm_spots,
        "regional_foods": food_rows,
    }


@router.get("/foods")
def list_regional_foods(
    place_id: Optional[str] = None,
    region: Optional[str] = None,
    subregion: Optional[str] = None,
    category: Optional[str] = None,
    q: Optional[str] = None,
    lang: str = Query(default="en"),
    limit: int = Query(default=6, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    fq = db.query(RegionalFood)
    if place_id:
        fq = fq.filter(RegionalFood.place_id == place_id)
    if region:
        fq = fq.filter(
            RegionalFood.district.ilike(f"%{region}%")
            | RegionalFood.state.ilike(f"%{region}%")
            | RegionalFood.cuisine_subregion.ilike(f"%{region}%")
            | RegionalFood.name.ilike(f"%{region}%")
        )
    if subregion:
        fq = fq.filter(RegionalFood.cuisine_subregion.ilike(f"%{subregion}%"))
    if category:
        fq = fq.filter(RegionalFood.dish_category.ilike(f"%{category}%"))
    if q:
        fq = fq.filter(
            RegionalFood.name.ilike(f"%{q}%")
            | RegionalFood.short_description.ilike(f"%{q}%")
            | RegionalFood.cuisine_subregion.ilike(f"%{q}%")
            | RegionalFood.district.ilike(f"%{q}%")
        )

    total = fq.count()
    rows = fq.order_by(RegionalFood.state.desc(), RegionalFood.name.asc()).offset(offset).limit(limit).all()
    subregions = sorted({r[0] for r in db.query(RegionalFood.cuisine_subregion).distinct().all() if r[0]})

    return {
        "items": [localize_food(f, lang) for f in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": (offset + len(rows)) < total,
        "next_offset": (offset + len(rows)) if (offset + len(rows)) < total else None,
        "available_subregions": subregions,
    }


@router.get("/itineraries")
def list_my_itineraries(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(TravelItinerary).filter(TravelItinerary.user_id == current_user.id).order_by(TravelItinerary.created_at.desc()).all()
    items = []
    for it in rows:
        stops = db.query(ItineraryStop).filter(ItineraryStop.itinerary_id == it.id).order_by(ItineraryStop.stop_order.asc()).all()
        items.append(
            {
                "id": it.id,
                "title": it.title,
                "origin_label": it.origin_label,
                "origin_lat": it.origin_lat,
                "origin_lng": it.origin_lng,
                "destination_label": it.destination_label,
                "destination_lat": it.destination_lat,
                "destination_lng": it.destination_lng,
                "travel_mode": it.travel_mode,
                "distance_km": it.distance_km,
                "duration_minutes": it.duration_minutes,
                "route_provider": it.route_provider,
                "route_geometry": json.loads(it.route_geometry_json or "[]"),
                "notes": it.notes,
                "stops": [
                    {"id": s.id, "stop_order": s.stop_order, "name": s.name, "latitude": s.latitude, "longitude": s.longitude, "stop_note": s.stop_note}
                    for s in stops
                ],
                "created_at": it.created_at,
            }
        )
    return {"items": items}


@router.post("/itineraries", status_code=status.HTTP_201_CREATED)
def create_itinerary(
    payload: ItineraryCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    it = TravelItinerary(
        user_id=current_user.id,
        title=payload.title.strip(),
        origin_label=payload.origin_label,
        origin_lat=payload.origin_lat,
        origin_lng=payload.origin_lng,
        destination_label=payload.destination_label,
        destination_lat=payload.destination_lat,
        destination_lng=payload.destination_lng,
        travel_mode=payload.travel_mode,
        distance_km=payload.distance_km,
        duration_minutes=payload.duration_minutes,
        route_provider=payload.route_provider,
        route_geometry_json=json.dumps(payload.route_geometry),
        notes=payload.notes,
    )
    db.add(it)
    db.flush()
    for idx, st in enumerate(payload.stops, start=1):
        db.add(
            ItineraryStop(
                itinerary_id=it.id,
                stop_order=idx,
                place_id=st.place_id,
                name=st.name,
                latitude=st.latitude,
                longitude=st.longitude,
                stop_note=st.stop_note,
            )
        )
    db.commit()
    db.refresh(it)
    return {"id": it.id, "title": it.title}


@router.delete("/itineraries/{itinerary_id}")
def delete_itinerary(itinerary_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    it = db.query(TravelItinerary).filter(TravelItinerary.id == itinerary_id, TravelItinerary.user_id == current_user.id).first()
    if not it:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Itinerary not found.")
    db.delete(it)
    db.commit()
    return {"deleted": True}
