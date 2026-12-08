from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Index, Integer, String, Text
from app.core.database import Base
from app.models.auth import new_id, utcnow


class TransportAgency(Base):
    __tablename__ = "transport_agencies"

    id = Column(String(36), primary_key=True, default=new_id)
    agency_code = Column(String(64), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False)
    city = Column(String(120), nullable=False, index=True)
    mode = Column(String(48), default="bus", nullable=False)  # bus, metro, suburban_rail, multi
    official_url = Column(String(500), default="", nullable=False)
    gtfs_feed_url = Column(String(500), default="", nullable=False)
    gtfs_rt_url = Column(String(500), default="", nullable=False)
    feed_status = Column(String(64), default="static_published_timetable", nullable=False)
    feed_valid_until = Column(String(64), default="", nullable=False)
    last_synced_at = Column(DateTime(timezone=True), nullable=True)


class TransportStop(Base):
    __tablename__ = "transport_stops"
    __table_args__ = (Index("ix_tstops_coords", "latitude", "longitude"),)

    id = Column(String(36), primary_key=True, default=new_id)
    agency_id = Column(String(36), ForeignKey("transport_agencies.id", ondelete="CASCADE"), nullable=False, index=True)
    stop_code = Column(String(80), nullable=False, index=True)
    name = Column(String(220), nullable=False, index=True)
    stop_type = Column(String(48), default="bus_stop", nullable=False)  # bus_stop, metro_station, railway_station
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    city = Column(String(120), default="", nullable=False, index=True)
    interchange_info = Column(String(220), default="", nullable=False)


class TransportRoute(Base):
    __tablename__ = "transport_routes"

    id = Column(String(36), primary_key=True, default=new_id)
    agency_id = Column(String(36), ForeignKey("transport_agencies.id", ondelete="CASCADE"), nullable=False, index=True)
    route_short_name = Column(String(64), nullable=False, index=True)
    route_long_name = Column(String(240), nullable=False)
    mode = Column(String(48), default="bus", nullable=False)
    fare_note = Column(String(180), default="", nullable=False)
    interchange_stops_json = Column(Text, default="[]", nullable=False)


class TransportSchedule(Base):
    __tablename__ = "transport_schedules"

    id = Column(String(36), primary_key=True, default=new_id)
    route_id = Column(String(36), ForeignKey("transport_routes.id", ondelete="CASCADE"), nullable=False, index=True)
    stop_id = Column(String(36), ForeignKey("transport_stops.id", ondelete="CASCADE"), nullable=False, index=True)
    trip_headsign = Column(String(180), default="", nullable=False)
    departure_time = Column(String(32), nullable=False)
    arrival_time = Column(String(32), default="", nullable=False)
    service_days = Column(String(64), default="Published Timetable", nullable=False)
    is_live_tracked = Column(Boolean, default=False, nullable=False)
    feed_version_date = Column(String(64), default="", nullable=False)


class TransportLiveUpdate(Base):
    __tablename__ = "transport_live_updates"

    id = Column(String(36), primary_key=True, default=new_id)
    agency_id = Column(String(36), ForeignKey("transport_agencies.id", ondelete="CASCADE"), nullable=False, index=True)
    route_id = Column(String(36), ForeignKey("transport_routes.id", ondelete="SET NULL"), nullable=True)
    vehicle_label = Column(String(120), default="", nullable=False)
    alert_text = Column(Text, default="", nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    observed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class TravelItinerary(Base):
    __tablename__ = "travel_itineraries"

    id = Column(String(36), primary_key=True, default=new_id)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(220), nullable=False)
    origin_label = Column(String(220), default="", nullable=False)
    origin_lat = Column(Float, nullable=True)
    origin_lng = Column(Float, nullable=True)
    destination_label = Column(String(220), nullable=False)
    destination_lat = Column(Float, nullable=False)
    destination_lng = Column(Float, nullable=False)
    travel_mode = Column(String(32), default="driving", nullable=False)
    distance_km = Column(Float, nullable=True)
    duration_minutes = Column(Float, nullable=True)
    route_provider = Column(String(80), default="OSRM OpenStreetMap", nullable=False)
    route_geometry_json = Column(Text, default="[]", nullable=False)
    notes = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ItineraryStop(Base):
    __tablename__ = "itinerary_stops"

    id = Column(String(36), primary_key=True, default=new_id)
    itinerary_id = Column(String(36), ForeignKey("travel_itineraries.id", ondelete="CASCADE"), nullable=False, index=True)
    stop_order = Column(Integer, default=1, nullable=False)
    place_id = Column(String(36), ForeignKey("cultural_places.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(220), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    stop_note = Column(Text, default="", nullable=False)
