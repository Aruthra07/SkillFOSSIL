import json
import math
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.integrations.media_commons import normalize_image_list
from app.models.atlas import AccommodationRecord, CulturalPlace, NearbyPlace
from app.models.editorial import DataSyncLog, SourceProvenance


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 2)


def _slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:160] or "place"


def _log_sync(db: Session, source_name: str, sync_type: str, status: str, count: int, msg: str) -> None:
    db.add(DataSyncLog(source_name=source_name, sync_type=sync_type, status=status, records_processed=count, message=msg))
    prov = db.query(SourceProvenance).filter(SourceProvenance.source_name == source_name).first()
    if prov:
        if status == "success":
            prov.last_successful_at = datetime.now(timezone.utc)
            prov.reliability_status = "Active"
            prov.last_error = ""
        else:
            prov.last_failed_at = datetime.now(timezone.utc)
            prov.reliability_status = "Degraded (Using Cached Data)" if status == "fallback" else "Failed"
            prov.last_error = msg[:500]


class GeoService:
    """Server-side geocoding, Wikipedia enrichment, Overpass nearby discovery, and OSRM/ORS routing."""

    _last_nominatim_ts: float = 0.0

    def _respect_nominatim_rate(self) -> None:
        elapsed = time.time() - self._last_nominatim_ts
        if elapsed < 1.05:
            time.sleep(1.05 - elapsed)
        self._last_nominatim_ts = time.time()

    def search_places(self, db: Session, query: str, limit: int = 8) -> Dict[str, Any]:
        q_clean = query.strip()
        # 1. Check local database cache first
        local_matches = (
            db.query(CulturalPlace)
            .filter(
                CulturalPlace.name.ilike(f"%{q_clean}%")
                | CulturalPlace.local_name.ilike(f"%{q_clean}%")
                | CulturalPlace.district.ilike(f"%{q_clean}%")
                | CulturalPlace.state.ilike(f"%{q_clean}%")
            )
            .limit(limit)
            .all()
        )
        results: List[Dict[str, Any]] = [self.serialize_place(p) for p in local_matches]
        seen_names = {r["name"].lower() for r in results}

        # 2. Query Photon / Nominatim for live global geocoding
        live_status = "live"
        source_note = "OpenStreetMap Nominatim / Photon"
        try:
            self._respect_nominatim_rate()
            headers = {"User-Agent": settings.NOMINATIM_USER_AGENT}
            resp = httpx.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": q_clean, "format": "jsonv2", "addressdetails": 1, "limit": limit},
                headers=headers,
                timeout=8.0,
            )
            if resp.status_code == 200:
                items = resp.json()
                for item in items:
                    disp = item.get("display_name", "")
                    short_name = disp.split(",")[0].strip() or q_clean
                    addr = item.get("address", {})
                    lat = float(item["lat"])
                    lng = float(item["lon"])
                    if short_name.lower() in seen_names:
                        continue
                    seen_names.add(short_name.lower())
                    place = self._upsert_external_place(
                        db,
                        name=short_name,
                        district=addr.get("state_district") or addr.get("county") or addr.get("city") or "",
                        state=addr.get("state") or "",
                        country=addr.get("country") or "",
                        lat=lat,
                        lng=lng,
                        category=(item.get("type") or "Place").replace("_", " ").title(),
                        external_ref_id=f"osm:{item.get('osm_type','')}:{item.get('osm_id','')}",
                        source_url=f"https://www.openstreetmap.org/{item.get('osm_type','')}/{item.get('osm_id','')}",
                    )
                    results.append(self.serialize_place(place))
                _log_sync(db, "OpenStreetMap Nominatim", "osm", "success", len(items), f"Geocoded '{q_clean}'")
                db.commit()
            else:
                live_status = "fallback"
                _log_sync(db, "OpenStreetMap Nominatim", "osm", "fallback", len(results), f"HTTP {resp.status_code}")
                db.commit()
        except Exception as exc:
            # Try Photon fallback before relying solely on cached DB
            try:
                p_resp = httpx.get("https://photon.komoot.io/api/", params={"q": q_clean, "limit": limit}, timeout=6.0)
                if p_resp.status_code == 200:
                    feats = p_resp.json().get("features", [])
                    for f in feats:
                        props = f.get("properties", {})
                        coords = f.get("geometry", {}).get("coordinates", [0, 0])
                        name = props.get("name") or q_clean
                        if name.lower() in seen_names:
                            continue
                        seen_names.add(name.lower())
                        place = self._upsert_external_place(
                            db,
                            name=name,
                            district=props.get("county") or props.get("city") or "",
                            state=props.get("state") or "",
                            country=props.get("country") or "",
                            lat=float(coords[1]),
                            lng=float(coords[0]),
                            category=(props.get("osm_value") or "Place").replace("_", " ").title(),
                            external_ref_id=f"photon:{props.get('osm_id','')}",
                            source_url="https://photon.komoot.io/",
                        )
                        results.append(self.serialize_place(place))
                    source_note = "Komoot Photon (OpenStreetMap)"
                    _log_sync(db, "OpenStreetMap Nominatim", "osm", "success", len(feats), f"Photon geocoded '{q_clean}'")
                    db.commit()
                else:
                    live_status = "cached_fallback"
                    _log_sync(db, "OpenStreetMap Nominatim", "osm", "fallback", len(results), str(exc))
                    db.commit()
            except Exception as exc2:
                live_status = "cached_fallback"
                _log_sync(db, "OpenStreetMap Nominatim", "osm", "fallback", len(results), str(exc2))
                db.commit()

        return {"query": q_clean, "status": live_status, "source": source_note, "items": results[:limit]}

    def autocomplete_places(self, db: Session, query: str, limit: int = 8) -> List[Dict[str, Any]]:
        """Fast autocomplete combining local cached heritage hubs and Komoot Photon / Nominatim."""
        q_clean = query.strip()
        if len(q_clean) < 2:
            return []
        suggestions: List[Dict[str, Any]] = []
        seen = set()

        local_matches = (
            db.query(CulturalPlace)
            .filter(
                CulturalPlace.name.ilike(f"%{q_clean}%")
                | CulturalPlace.local_name.ilike(f"%{q_clean}%")
                | CulturalPlace.district.ilike(f"%{q_clean}%")
                | CulturalPlace.state.ilike(f"%{q_clean}%")
            )
            .limit(4)
            .all()
        )
        for p in local_matches:
            key = f"{p.name.lower()}|{round(p.latitude, 2)}|{round(p.longitude, 2)}"
            seen.add(key)
            suggestions.append(
                {
                    "place_id": p.id,
                    "slug": p.slug,
                    "name": p.name,
                    "local_name": p.local_name,
                    "subtitle": ", ".join(filter(None, [p.district, p.state, p.country])),
                    "category": p.place_category,
                    "latitude": p.latitude,
                    "longitude": p.longitude,
                    "zoom_hint": 12,
                    "source": "Archival Explorer Ledger",
                }
            )

        # Live Photon API (no 1 req/s block; ideal for responsive global autocomplete)
        try:
            p_resp = httpx.get("https://photon.komoot.io/api/", params={"q": q_clean, "limit": limit}, timeout=5.0)
            if p_resp.status_code == 200:
                for f in p_resp.json().get("features", []):
                    props = f.get("properties", {})
                    coords = f.get("geometry", {}).get("coordinates", [0, 0])
                    name = props.get("name") or props.get("street") or props.get("city") or q_clean
                    lat, lng = float(coords[1]), float(coords[0])
                    key = f"{name.lower()}|{round(lat, 2)}|{round(lng, 2)}"
                    if key in seen:
                        continue
                    seen.add(key)
                    osm_val = (props.get("osm_value") or "place").replace("_", " ").title()
                    zoom_hint = 14 if props.get("osm_value") in ("monument", "temple", "attraction", "museum", "historic", "residential") else 11
                    suggestions.append(
                        {
                            "place_id": None,
                            "slug": None,
                            "name": name,
                            "local_name": "",
                            "subtitle": ", ".join(filter(None, [props.get("street"), props.get("city") or props.get("county"), props.get("state"), props.get("country")])),
                            "category": osm_val,
                            "latitude": lat,
                            "longitude": lng,
                            "zoom_hint": zoom_hint,
                            "source": "OpenStreetMap / Photon Live",
                        }
                    )
        except Exception:
            pass

        return suggestions[:limit]

    def reverse_geocode(self, db: Session, lat: float, lng: float) -> Dict[str, Any]:
        try:
            self._respect_nominatim_rate()
            resp = httpx.get(
                "https://nominatim.openstreetmap.org/reverse",
                params={"lat": lat, "lon": lng, "format": "jsonv2", "addressdetails": 1},
                headers={"User-Agent": settings.NOMINATIM_USER_AGENT},
                timeout=8.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                addr = data.get("address", {})
                name = data.get("name") or addr.get("town") or addr.get("city") or addr.get("village") or f"{lat:.4f}, {lng:.4f}"
                place = self._upsert_external_place(
                    db,
                    name=name,
                    district=addr.get("state_district") or addr.get("county") or "",
                    state=addr.get("state") or "",
                    country=addr.get("country") or "",
                    lat=lat,
                    lng=lng,
                    category="Selected Coordinates",
                    external_ref_id=f"osm:{data.get('osm_type','')}:{data.get('osm_id','')}",
                    source_url=f"https://www.openstreetmap.org/?mlat={lat}&mlon={lng}",
                )
                db.commit()
                return self.serialize_place(place)
        except Exception:
            pass
        # Fallback synthetic coordinate record without inventing place names
        place = self._upsert_external_place(
            db,
            name=f"Coordinates ({lat:.4f}, {lng:.4f})",
            district="",
            state="",
            country="",
            lat=lat,
            lng=lng,
            category="Coordinates",
            external_ref_id=f"coords:{lat:.4f}:{lng:.4f}",
            source_url=f"https://www.openstreetmap.org/?mlat={lat}&mlon={lng}",
        )
        db.commit()
        return self.serialize_place(place)

    def _upsert_external_place(
        self,
        db: Session,
        name: str,
        district: str,
        state: str,
        country: str,
        lat: float,
        lng: float,
        category: str,
        external_ref_id: str,
        source_url: str,
    ) -> CulturalPlace:
        existing = db.query(CulturalPlace).filter(CulturalPlace.name == name, CulturalPlace.state == state).first()
        if existing:
            return existing

        slug_base = _slugify(f"{name}-{state}" if state else name)
        slug = slug_base
        idx = 1
        while db.query(CulturalPlace).filter(CulturalPlace.slug == slug).first():
            idx += 1
            slug = f"{slug_base}-{idx}"

        wiki_summary, wiki_url = self._fetch_wikipedia_summary(name)
        place = CulturalPlace(
            slug=slug,
            name=name,
            district=district,
            state=state,
            country=country,
            latitude=lat,
            longitude=lng,
            place_category=category,
            historical_background=wiki_summary,
            source_name="Wikipedia REST + OpenStreetMap Nominatim" if wiki_summary else "OpenStreetMap Nominatim",
            source_url=wiki_url or source_url,
            external_ref_id=external_ref_id,
            verification_status="Verified External Summary" if wiki_summary else "Geocoded Location",
        )
        db.add(place)
        db.flush()
        return place

    def _fetch_wikipedia_summary(self, title: str) -> Tuple[str, str]:
        try:
            slug = title.strip().replace(" ", "_")
            resp = httpx.get(
                f"https://en.wikipedia.org/api/rest_v1/page/summary/{slug}",
                headers={"User-Agent": settings.NOMINATIM_USER_AGENT},
                timeout=5.0,
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("type") != "disambiguation" and data.get("extract"):
                    return data["extract"][:1200], data.get("content_urls", {}).get("desktop", {}).get("page", "")
        except Exception:
            pass
        return "", ""

    def discover_nearby(
        self,
        db: Session,
        place: CulturalPlace,
        radius_km: float = 10.0,
        category_filter: Optional[str] = None,
    ) -> Dict[str, Any]:
        radius_m = int(min(max(radius_km, 1.0), 25.0) * 1000)
        lat, lng = place.latitude, place.longitude
        overpass_query = f"""
        [out:json][timeout:14];
        (
          node(around:{radius_m},{lat},{lng})["historic"];
          way(around:{radius_m},{lat},{lng})["historic"];
          node(around:{radius_m},{lat},{lng})["tourism"~"museum|attraction|artwork|viewpoint|gallery|hotel|guest_house|hostel|motel|chalet"];
          way(around:{radius_m},{lat},{lng})["tourism"~"museum|attraction|gallery|hotel|guest_house|hostel|motel|chalet"];
          node(around:{radius_m},{lat},{lng})["amenity"~"place_of_worship|library|arts_centre|marketplace|bus_station|restaurant|cafe|bakery|monastery"];
          node(around:{radius_m},{lat},{lng})["railway"~"station|halt|subway_entrance"];
          node(around:{radius_m},{lat},{lng})["highway"="bus_stop"];
          node(around:{radius_m},{lat},{lng})["waterway"="waterfall"];
        );
        out center 95;
        """
        status_label = "live"
        try:
            resp = httpx.post(
                "https://overpass-api.de/api/interpreter",
                data={"data": overpass_query},
                headers={"User-Agent": settings.NOMINATIM_USER_AGENT},
                timeout=15.0,
            )
            if resp.status_code == 200:
                elements = resp.json().get("elements", [])
                # Refresh cached nearby & accommodation rows for this place
                db.query(NearbyPlace).filter(NearbyPlace.anchor_place_id == place.id).delete()
                db.query(AccommodationRecord).filter(AccommodationRecord.anchor_place_id == place.id).delete()
                seen_keys = set()
                for el in elements:
                    tags = el.get("tags", {})
                    name = tags.get("name")
                    if not name:
                        continue
                    elat = el.get("lat") or el.get("center", {}).get("lat")
                    elng = el.get("lon") or el.get("center", {}).get("lon")
                    if elat is None or elng is None:
                        continue
                    dist = haversine_km(lat, lng, float(elat), float(elng))
                    key = (name.lower(), round(float(elat), 3), round(float(elng), 3))
                    if key in seen_keys:
                        continue
                    seen_keys.add(key)
                    addr = ", ".join(filter(None, [tags.get("addr:street"), tags.get("addr:city"), tags.get("addr:state")]))
                    tourism = tags.get("tourism", "")
                    is_ashram = "ashram" in name.lower() or "mutt" in name.lower() or "dharamshala" in name.lower()
                    if tourism in ("hotel", "guest_house", "hostel", "motel", "chalet") or (
                        tags.get("amenity") == "monastery" and is_ashram
                    ):
                        resolved_stay_type = "ashram" if is_ashram else ("homestay" if tourism == "chalet" else tourism)
                        db.add(
                            AccommodationRecord(
                                anchor_place_id=place.id,
                                osm_id=f"{el.get('type','')}/{el.get('id','')}",
                                name=name,
                                stay_type=resolved_stay_type,
                                distance_km=dist,
                                address=addr,
                                latitude=float(elat),
                                longitude=float(elng),
                                website=tags.get("website") or tags.get("contact:website") or "",
                                phone=tags.get("phone") or tags.get("contact:phone") or "",
                                accessibility_info=f"Wheelchair: {tags['wheelchair']}" if tags.get("wheelchair") else "",
                                data_source="OpenStreetMap Overpass API",
                            )
                        )
                    else:
                        cat = self._classify_osm_tags(tags)
                        db.add(
                            NearbyPlace(
                                anchor_place_id=place.id,
                                osm_id=f"{el.get('type','')}/{el.get('id','')}",
                                name=name,
                                category=cat,
                                distance_km=dist,
                                address=addr,
                                latitude=float(elat),
                                longitude=float(elng),
                                opening_hours=tags.get("opening_hours") or "",
                                website=tags.get("website") or tags.get("contact:website") or "",
                                phone=tags.get("phone") or tags.get("contact:phone") or "",
                                data_source="OpenStreetMap Overpass API",
                            )
                        )
                _log_sync(db, "OpenStreetMap Overpass API", "osm", "success", len(seen_keys), f"Nearby search around {place.name}")
                db.commit()
            else:
                status_label = "cached_fallback"
                _log_sync(db, "OpenStreetMap Overpass API", "osm", "fallback", 0, f"Overpass HTTP {resp.status_code}")
                db.commit()
        except Exception as exc:
            status_label = "cached_fallback"
            _log_sync(db, "OpenStreetMap Overpass API", "osm", "fallback", 0, str(exc))
            db.commit()

        nq = db.query(NearbyPlace).filter(NearbyPlace.anchor_place_id == place.id, NearbyPlace.distance_km <= radius_km)
        if category_filter:
            nq = nq.filter(NearbyPlace.category == category_filter)
        nearby_rows = nq.order_by(NearbyPlace.distance_km.asc()).all()
        stay_rows = (
            db.query(AccommodationRecord)
            .filter(AccommodationRecord.anchor_place_id == place.id, AccommodationRecord.distance_km <= radius_km)
            .order_by(AccommodationRecord.distance_km.asc())
            .all()
        )
        return {
            "status": status_label,
            "radius_km": radius_km,
            "nearby": [
                {
                    "id": n.id,
                    "name": n.name,
                    "category": n.category,
                    "distance_km": n.distance_km,
                    "address": n.address,
                    "latitude": n.latitude,
                    "longitude": n.longitude,
                    "opening_hours": n.opening_hours or "Opening hours unverified",
                    "website": n.website,
                    "phone": n.phone,
                    "data_source": n.data_source,
                    "retrieved_at": n.retrieved_at,
                }
                for n in nearby_rows
            ],
            "accommodations": [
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
                    "data_source": a.data_source,
                }
                for a in stay_rows
            ],
        }

    def _classify_osm_tags(self, tags: Dict[str, str]) -> str:
        if tags.get("railway") in ("station", "halt", "subway_entrance") or tags.get("highway") == "bus_stop" or tags.get("amenity") == "bus_station":
            return "Public transport station"
        if tags.get("tourism") == "museum":
            return "Museum"
        if tags.get("tourism") in ("gallery", "artwork") or tags.get("amenity") == "arts_centre":
            return "Art gallery & Cultural centre"
        if tags.get("amenity") in ("restaurant", "cafe", "bakery"):
            return "Traditional eatery & local food"
        if tags.get("amenity") == "library":
            return "Library & Archive"
        if tags.get("amenity") == "marketplace":
            return "Traditional market"
        if tags.get("amenity") == "place_of_worship":
            return "Religious heritage site"
        if tags.get("historic") in ("fort", "castle", "palace"):
            return "Fort & Palace"
        if tags.get("historic") == "archaeological_site":
            return "Archaeological site"
        if tags.get("waterway") == "waterfall" or tags.get("tourism") == "viewpoint":
            return "Natural landscape & Viewpoint"
        if tags.get("historic"):
            return "Historical monument"
        return "Local attraction"

    def calculate_route(
        self,
        db: Session,
        origin_lat: float,
        origin_lng: float,
        dest_lat: float,
        dest_lng: float,
        mode: str = "driving",
    ) -> Dict[str, Any]:
        profile = {
            "driving": "driving",
            "car": "driving",
            "bike": "driving",
            "bus": "driving",
            "train": "driving",
            "walking": "foot",
            "cycling": "bike",
            "bicycle": "bike",
        }.get(mode, "driving")
        # Optional OpenRouteService if configured
        if settings.OPENROUTESERVICE_API_KEY.strip():
            ors_profile = {
                "driving": "driving-car",
                "car": "driving-car",
                "bike": "driving-car",
                "bus": "driving-car",
                "train": "driving-car",
                "walking": "foot-walking",
                "cycling": "cycling-regular",
                "bicycle": "cycling-regular",
            }.get(mode, "driving-car")
            try:
                resp = httpx.post(
                    f"https://api.openrouteservice.org/v2/directions/{ors_profile}/geojson",
                    headers={"Authorization": settings.OPENROUTESERVICE_API_KEY, "Content-Type": "application/json"},
                    json={"coordinates": [[origin_lng, origin_lat], [dest_lng, dest_lat]]},
                    timeout=10.0,
                )
                if resp.status_code == 200:
                    feat = resp.json()["features"][0]
                    summary = feat["properties"]["summary"]
                    return {
                        "provider": "OpenRouteService",
                        "mode": mode,
                        "distance_km": round(summary["distance"] / 1000.0, 2),
                        "duration_minutes": round(summary["duration"] / 60.0, 1),
                        "coordinates": feat["geometry"]["coordinates"],
                        "is_estimated_straight_line": False,
                    }
            except Exception:
                pass

        # Default free OpenStreetMap OSRM routing
        try:
            url = f"https://router.project-osrm.org/route/v1/{profile}/{origin_lng},{origin_lat};{dest_lng},{dest_lat}"
            resp = httpx.get(
                url,
                params={"overview": "full", "geometries": "geojson", "alternatives": "true", "steps": "true"},
                headers={"User-Agent": settings.NOMINATIM_USER_AGENT},
                timeout=10.0,
            )
            if resp.status_code == 200 and resp.json().get("routes"):
                routes = resp.json()["routes"]
                primary = routes[0]
                _log_sync(db, "OSRM Routing (OpenStreetMap)", "osm", "success", len(routes), f"Routed {mode}")
                db.commit()
                return {
                    "provider": "OSRM (OpenStreetMap)",
                    "mode": mode,
                    "distance_km": round(primary["distance"] / 1000.0, 2),
                    "duration_minutes": round(primary["duration"] / 60.0, 1),
                    "coordinates": primary["geometry"]["coordinates"],
                    "alternatives": [
                        {
                            "distance_km": round(r["distance"] / 1000.0, 2),
                            "duration_minutes": round(r["duration"] / 60.0, 1),
                        }
                        for r in routes[1:3]
                    ],
                    "is_estimated_straight_line": False,
                }
        except Exception as exc:
            _log_sync(db, "OSRM Routing (OpenStreetMap)", "osm", "fallback", 0, str(exc))
            db.commit()

        # Honest straight-line distance fallback when external router is unreachable (never fabricates travel time)
        dist = haversine_km(origin_lat, origin_lng, dest_lat, dest_lng)
        return {
            "provider": "Offline Great-Circle Fallback (External router unreachable)",
            "mode": mode,
            "distance_km": dist,
            "duration_minutes": None,
            "coordinates": [[origin_lng, origin_lat], [dest_lng, dest_lat]],
            "alternatives": [],
            "is_estimated_straight_line": True,
            "notice": "Routing service unreachable; showing geodesic straight-line distance without fabricated road duration.",
        }

    def serialize_place(self, p: CulturalPlace) -> dict:
        return {
            "id": p.id,
            "slug": p.slug,
            "name": p.name,
            "local_name": p.local_name,
            "district": p.district,
            "state": p.state,
            "country": p.country,
            "latitude": p.latitude,
            "longitude": p.longitude,
            "elevation_m": p.elevation_m,
            "place_category": p.place_category,
            "historical_background": p.historical_background,
            "cultural_significance": p.cultural_significance,
            "architectural_style": p.architectural_style,
            "historical_periods": json.loads(p.historical_periods_json or "[]"),
            "communities": json.loads(p.communities_json or "[]"),
            "festivals": json.loads(p.festivals_json or "[]"),
            "visitor_facilities": json.loads(p.visitor_facilities_json or "[]"),
            "accessibility_info": p.accessibility_info,
            "gallery": normalize_image_list(json.loads(p.gallery_json or "[]")),
            "source_name": p.source_name,
            "source_url": p.source_url,
            "verification_status": p.verification_status,
            "retrieved_at": p.retrieved_at,
            "updated_at": p.updated_at,
        }


geo_service = GeoService()
