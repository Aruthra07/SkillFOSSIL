import csv
import io
import json
import zipfile
from datetime import datetime, timezone
from typing import Any, Dict, List

import httpx
from sqlalchemy.orm import Session

from app.integrations.geo_service import haversine_km
from app.models.editorial import DataSyncLog
from app.models.travel import TransportAgency, TransportRoute, TransportSchedule, TransportStop


class GTFSService:
    """Ingests standard GTFS ZIP bundles (CUMTA / India_GTFS / agency feeds) with strict freshness labels."""

    def ingest_gtfs_zip_bytes(
        self,
        db: Session,
        raw_bytes: bytes,
        agency_code: str,
        city: str,
        mode: str,
        official_url: str,
        feed_url: str = "",
    ) -> Dict[str, Any]:
        zf = zipfile.ZipFile(io.BytesIO(raw_bytes))
        names = set(zf.namelist())

        agency_name = agency_code.upper()
        if "agency.txt" in names:
            with zf.open("agency.txt") as f:
                reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))
                first = next(reader, None)
                if first and first.get("agency_name"):
                    agency_name = first["agency_name"].strip()

        valid_until = "Unspecified in feed_info.txt"
        if "feed_info.txt" in names:
            with zf.open("feed_info.txt") as f:
                reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))
                info = next(reader, None)
                if info and info.get("feed_end_date"):
                    valid_until = info["feed_end_date"].strip()

        agency = db.query(TransportAgency).filter(TransportAgency.agency_code == agency_code).first()
        if not agency:
            agency = TransportAgency(agency_code=agency_code, name=agency_name, city=city, mode=mode)
            db.add(agency)
            db.flush()
        agency.name = agency_name
        agency.official_url = official_url
        agency.gtfs_feed_url = feed_url
        agency.feed_valid_until = valid_until
        agency.feed_status = "static_published_timetable"
        agency.last_synced_at = datetime.now(timezone.utc)

        # Clear prior stops/routes for clean re-import
        db.query(TransportStop).filter(TransportStop.agency_id == agency.id).delete()
        db.query(TransportRoute).filter(TransportRoute.agency_id == agency.id).delete()
        db.flush()

        stop_map: Dict[str, TransportStop] = {}
        if "stops.txt" in names:
            with zf.open("stops.txt") as f:
                reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))
                for idx, row in enumerate(reader):
                    if idx >= 1500:
                        break
                    try:
                        lat = float(row.get("stop_lat", ""))
                        lng = float(row.get("stop_lon", ""))
                    except ValueError:
                        continue
                    stop = TransportStop(
                        agency_id=agency.id,
                        stop_code=row.get("stop_id", f"S{idx}"),
                        name=(row.get("stop_name") or f"Stop {idx}").strip(),
                        stop_type="metro_station" if mode == "metro" else ("railway_station" if mode == "suburban_rail" else "bus_stop"),
                        latitude=lat,
                        longitude=lng,
                        city=city,
                    )
                    db.add(stop)
                    stop_map[stop.stop_code] = stop

        route_map: Dict[str, TransportRoute] = {}
        if "routes.txt" in names:
            with zf.open("routes.txt") as f:
                reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))
                for idx, row in enumerate(reader):
                    if idx >= 500:
                        break
                    r = TransportRoute(
                        agency_id=agency.id,
                        route_short_name=(row.get("route_short_name") or row.get("route_id") or f"R{idx}").strip(),
                        route_long_name=(row.get("route_long_name") or row.get("route_short_name") or "Transit Route").strip(),
                        mode=mode,
                    )
                    db.add(r)
                    route_map[row.get("route_id", r.route_short_name)] = r

        db.flush()

        trip_to_route: Dict[str, tuple[str, str]] = {}
        if "trips.txt" in names:
            with zf.open("trips.txt") as f:
                reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))
                for idx, row in enumerate(reader):
                    if idx >= 3000:
                        break
                    rid = row.get("route_id", "")
                    if rid in route_map:
                        trip_to_route[row.get("trip_id", "")] = (route_map[rid].id, row.get("trip_headsign", ""))

        sched_count = 0
        if "stop_times.txt" in names and trip_to_route:
            with zf.open("stop_times.txt") as f:
                reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))
                for row in reader:
                    if sched_count >= 2500:
                        break
                    tid = row.get("trip_id", "")
                    sid = row.get("stop_id", "")
                    if tid in trip_to_route and sid in stop_map:
                        route_id, headsign = trip_to_route[tid]
                        db.add(
                            TransportSchedule(
                                route_id=route_id,
                                stop_id=stop_map[sid].id,
                                trip_headsign=headsign,
                                departure_time=row.get("departure_time", ""),
                                arrival_time=row.get("arrival_time", ""),
                                service_days="Published GTFS Schedule (Static)",
                                is_live_tracked=False,
                                feed_version_date=valid_until,
                            )
                        )
                        sched_count += 1

        db.add(
            DataSyncLog(
                source_name=agency.name,
                sync_type="gtfs",
                status="success",
                records_processed=len(stop_map) + len(route_map),
                message=f"Ingested {len(stop_map)} stops, {len(route_map)} routes, {sched_count} stop_times",
            )
        )
        db.commit()
        return {
            "agency": agency.name,
            "stops_imported": len(stop_map),
            "routes_imported": len(route_map),
            "schedules_imported": sched_count,
            "feed_valid_until": valid_until,
        }

    def sync_from_url(self, db: Session, url: str, agency_code: str, city: str, mode: str, official_url: str) -> Dict[str, Any]:
        resp = httpx.get(url, timeout=25.0, follow_redirects=True)
        resp.raise_for_status()
        return self.ingest_gtfs_zip_bytes(db, resp.content, agency_code, city, mode, official_url, feed_url=url)

    def find_nearby_transit(self, db: Session, lat: float, lng: float, radius_km: float = 15.0) -> Dict[str, Any]:
        stops = db.query(TransportStop).all()
        nearby_stops: List[Dict[str, Any]] = []
        for s in stops:
            d = haversine_km(lat, lng, s.latitude, s.longitude)
            if d <= radius_km:
                agency = db.query(TransportAgency).filter(TransportAgency.id == s.agency_id).first()
                schedules = db.query(TransportSchedule).filter(TransportSchedule.stop_id == s.id).limit(8).all()
                routes_info = []
                for sc in schedules:
                    rt = db.query(TransportRoute).filter(TransportRoute.id == sc.route_id).first()
                    if rt:
                        routes_info.append(
                            {
                                "route_short_name": rt.route_short_name,
                                "route_long_name": rt.route_long_name,
                                "headsign": sc.trip_headsign,
                                "departure_time": sc.departure_time,
                                "arrival_time": sc.arrival_time,
                                "fare_note": rt.fare_note,
                                "is_live_tracked": sc.is_live_tracked,
                            }
                        )
                nearby_stops.append(
                    {
                        "id": s.id,
                        "name": s.name,
                        "stop_type": s.stop_type,
                        "distance_km": d,
                        "walking_minutes_est": round((d / 4.5) * 60) if d <= 3.0 else None,
                        "latitude": s.latitude,
                        "longitude": s.longitude,
                        "interchange_info": s.interchange_info,
                        "agency_name": agency.name if agency else "Transit Agency",
                        "official_url": agency.official_url if agency else "",
                        "feed_status": agency.feed_status if agency else "static_published_timetable",
                        "feed_valid_until": agency.feed_valid_until if agency else "",
                        "last_synced_at": agency.last_synced_at if agency else None,
                        "schedules": routes_info,
                    }
                )
        nearby_stops.sort(key=lambda x: x["distance_km"])
        agencies = db.query(TransportAgency).all()
        return {
            "stops": nearby_stops[:20],
            "agencies": [
                {
                    "id": a.id,
                    "name": a.name,
                    "city": a.city,
                    "mode": a.mode,
                    "official_url": a.official_url,
                    "feed_status": a.feed_status,
                    "feed_valid_until": a.feed_valid_until,
                    "last_synced_at": a.last_synced_at,
                }
                for a in agencies
            ],
            "freshness_notice": (
                "Published GTFS timetables reflect official/open static schedule snapshots unless explicitly marked live-tracked. "
                "Verify active service hours on the operator's official portal before departure."
            ),
        }


gtfs_service = GTFSService()
