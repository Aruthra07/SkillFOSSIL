"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  ArchiveStateBanner,
  AttributedImage,
  BrassButton,
  OrnamentalDivider,
  ParchmentCard,
  WaxSealBadge,
} from "@/components/heritage/Primitives";
import { SailingShipIcon } from "@/components/heritage/EngravedIcons";
import { MapLibreAtlas } from "@/components/atlas/MapLibreAtlas";
import { VoyageModeKey, VoyageTrailConnector } from "@/components/voyage/AntiqueIllustrations";
import { TraditionalFoodExplorer } from "@/components/voyage/TraditionalFoodExplorer";
import { TravelCompanionBar } from "@/components/voyage/TravelCompanionBar";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

const DESTINATION_PRESETS = [
  { name: "Kanchipuram", lat: 12.8342, lng: 79.7036 },
  { name: "Thanjavur", lat: 10.7828, lng: 79.1318 },
  { name: "Madurai", lat: 9.9195, lng: 78.1193 },
  { name: "Aranmula", lat: 9.3275, lng: 76.6889 },
  { name: "Kondapalli", lat: 16.6186, lng: 80.5382 },
];

function TravelPlannerInner() {
  const { user, lang, t } = useArchive();
  const params = useSearchParams();

  const [originLabel, setOriginLabel] = useState("Chennai Central");
  const [originLat, setOriginLat] = useState(13.0827);
  const [originLng, setOriginLng] = useState(80.2707);

  const [destLabel, setDestLabel] = useState(params.get("dest") || "Thanjavur");
  const [destLat, setDestLat] = useState(Number(params.get("lat")) || 10.7828);
  const [destLng, setDestLng] = useState(Number(params.get("lng")) || 79.1318);
  const placeId = params.get("place_id") || "";

  const paramMode = params.get("mode") as VoyageModeKey | null;
  const [mode, setMode] = useState<VoyageModeKey>(
    paramMode && ["walking", "bicycle", "bus", "train", "car", "bike"].includes(paramMode)
      ? paramMode
      : "train"
  );
  const [stayFilter, setStayFilter] = useState<string>("");
  const [routeData, setRouteData] = useState<any | null>(null);
  const [transitData, setTransitData] = useState<any | null>(null);
  const [stays, setStays] = useState<any[]>([]);
  const [stayNotice, setStayNotice] = useState("");
  const [experiences, setExperiences] = useState<any | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  useEffect(() => {
    if (!paramMode && typeof window !== "undefined") {
      const saved = localStorage.getItem("archival_travel_mode") as VoyageModeKey | null;
      if (saved && ["walking", "bicycle", "bus", "train", "car", "bike"].includes(saved)) {
        setMode(saved);
      }
    }
  }, [paramMode]);

  const calculateAll = async (activeMode = mode, dLat = destLat, dLng = destLng, dLabel = destLabel) => {
    setLoading(true);
    setError(null);
    try {
      const [rt, tr, ac, ex] = await Promise.all([
        apiFetch<any>("/travel/route", {
          method: "POST",
          skipAuth: true,
          body: JSON.stringify({
            origin_lat: originLat,
            origin_lng: originLng,
            dest_lat: dLat,
            dest_lng: dLng,
            origin_label: originLabel,
            destination_label: dLabel,
            mode: activeMode,
          }),
        }),
        apiFetch<any>(`/travel/transit?lat=${dLat}&lng=${dLng}&radius_km=20`, { skipAuth: true }),
        apiFetch<any>(`/travel/accommodations${placeId ? `?place_id=${placeId}` : ""}`, { skipAuth: true }),
        apiFetch<any>(`/travel/experiences?region=${encodeURIComponent(dLabel)}&lang=${lang}`, { skipAuth: true }),
      ]);
      setRouteData(rt);
      setTransitData(tr);
      setStays(ac.items || []);
      setStayNotice(ac.honest_notice || "");
      setExperiences(ex);
    } catch (e: any) {
      setError(e.message || "Could not calculate route.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    calculateAll(mode, destLat, destLng, destLabel);
  }, [mode]);

  const handlePresetDest = (preset: { name: string; lat: number; lng: number }) => {
    setDestLabel(preset.name);
    setDestLat(preset.lat);
    setDestLng(preset.lng);
    calculateAll(mode, preset.lat, preset.lng, preset.name);
  };

  const useCurrentLocationAsOrigin = () => {
    if (typeof navigator === "undefined" || !navigator.geolocation) {
      setError("Geolocation unavailable.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setOriginLat(pos.coords.latitude);
        setOriginLng(pos.coords.longitude);
        setOriginLabel("My Current Location");
      },
      () => setError("Location permission denied.")
    );
  };

  const saveItinerary = async () => {
    if (!routeData?.route) return;
    try {
      await apiFetch("/travel/itineraries", {
        method: "POST",
        body: JSON.stringify({
          title: `${originLabel} → ${destLabel} (${mode})`,
          origin_label: originLabel,
          origin_lat: originLat,
          origin_lng: originLng,
          destination_label: destLabel,
          destination_lat: destLat,
          destination_lng: destLng,
          travel_mode: mode,
          distance_km: routeData.route.distance_km,
          duration_minutes: routeData.route.duration_minutes,
          route_provider: routeData.route.provider,
          route_geometry: routeData.route.coordinates || [],
          stops: [{ name: destLabel, latitude: destLat, longitude: destLng }],
        }),
      });
      setSavedMsg("Itinerary saved to your Saved Expeditions ledger.");
    } catch (e: any) {
      setError(e.message || "Sign in to save itineraries.");
    }
  };

  const filteredStays = stays.filter((s) => !stayFilter || s.stay_type === stayFilter);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border-primary)] pb-5">
        <div className="flex items-center gap-4">
          <SailingShipIcon size={44} />
          <div>
            <WaxSealBadge label={t.travelBadge} tone="burgundy" showEmblem />
            <h1 className="font-display text-4xl font-bold mt-1">{t.travelTitle}</h1>
          </div>
        </div>
        {user && routeData && (
          <BrassButton variant="primary" onClick={saveItinerary}>{t.travelSaveItinerary}</BrassButton>
        )}
      </div>

      {savedMsg && <ArchiveStateBanner kind="info" message={savedMsg} />}
      {error && <ArchiveStateBanner kind="error" message={error} />}

      {/* Playful Travel Companion (Synchronized with "/") */}
      <TravelCompanionBar selectedMode={mode} onModeChange={setMode} compact />

      {/* Origin / Quick Destination Strip */}
      <ParchmentCard accent="gold" className="space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-3 text-xs items-end">
          <div className="md:col-span-5">
            <label className="block font-heading uppercase text-[var(--text-accent)] mb-1">{t.travelOrigin}</label>
            <input value={originLabel} onChange={(e) => setOriginLabel(e.target.value)} className="w-full border px-3 py-2" />
            <button type="button" onClick={useCurrentLocationAsOrigin} className="mt-1 text-[11px] text-[var(--text-accent)] underline">
              {t.atlasUseLocation}
            </button>
          </div>
          <div className="md:col-span-5">
            <label className="block font-heading uppercase text-[var(--text-accent)] mb-1">{t.travelDestination}</label>
            <input value={destLabel} onChange={(e) => setDestLabel(e.target.value)} className="w-full border px-3 py-2" />
          </div>
          <div className="md:col-span-2">
            <BrassButton onClick={() => calculateAll(mode, destLat, destLng, destLabel)} disabled={loading} className="w-full">
              {loading ? t.travelCalculating : t.travelCalcBtn}
            </BrassButton>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2 pt-1 text-xs">
          <span className="font-heading text-[10px] uppercase tracking-wider text-[var(--text-muted)]">Heritage Hubs:</span>
          {DESTINATION_PRESETS.map((pr) => (
            <button
              key={pr.name}
              type="button"
              onClick={() => handlePresetDest(pr)}
              className={`border px-2.5 py-1 font-sans ${
                destLabel === pr.name
                  ? "border-[var(--accent-gold)] bg-[var(--btn-primary-bg)] text-[var(--btn-primary-text)]"
                  : "border-[var(--border-primary)] bg-[var(--surface-elevated)]"
              }`}
            >
              {pr.name}
            </button>
          ))}
        </div>
      </ParchmentCard>

      {/* Route Map + Vintage Railway/Coach Ticket */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7">
          <MapLibreAtlas
            center={[(originLng + destLng) / 2, (originLat + destLat) / 2]}
            zoom={7}
            markers={[
              { id: "orig", label: originLabel, latitude: originLat, longitude: originLng, tone: "transit" },
              { id: "dest", label: destLabel, latitude: destLat, longitude: destLng, tone: "primary" },
            ]}
            routeCoordinates={routeData?.route?.coordinates || []}
            heightClass="h-[400px]"
          />
        </div>

        <div className="lg:col-span-5 space-y-4">
          {routeData?.route && (
            <ParchmentCard accent="burgundy" className="border-2 border-dashed border-[var(--accent-gold)] space-y-3">
              <div className="flex justify-between items-center gap-2">
                <WaxSealBadge label={routeData.mode_advisor?.label || mode} tone="bronze" />
                <span className="font-mono text-[10px] text-[var(--text-muted)]">{routeData.route.provider}</span>
              </div>

              <div className="grid grid-cols-2 gap-3 border-y border-dashed border-[var(--border-primary)] py-3">
                <div>
                  <div className="font-heading text-[10px] uppercase text-[var(--text-accent)]">{t.travelDistance}</div>
                  <div className="font-display text-3xl font-bold">{routeData.route.distance_km} km</div>
                </div>
                <div>
                  <div className="font-heading text-[10px] uppercase text-[var(--text-accent)]">{t.travelDuration}</div>
                  <div className="font-display text-3xl font-bold">
                    {routeData.route.duration_minutes !== null ? `${Math.round(routeData.route.duration_minutes)} min` : "Unverified"}
                  </div>
                </div>
              </div>

              {routeData.mode_advisor?.advice && (
                <p className="font-annotation text-xs italic text-[var(--text-secondary)]">
                  {routeData.mode_advisor.advice}
                </p>
              )}
              {routeData.route.notice && <p className="text-xs italic text-[var(--text-accent)]">{routeData.route.notice}</p>}

              {routeData.nearby_rail_hubs?.length > 0 && (
                <div className="border-t border-[var(--border-subtle)] pt-2 text-xs space-y-1">
                  <div className="font-heading uppercase text-[10px] text-[var(--text-accent)]">Mapped Rail Junctions</div>
                  {routeData.nearby_rail_hubs.map((rh: any) => (
                    <div key={rh.name} className="bg-[var(--surface-elevated)] px-2 py-1">
                      <strong>{rh.name}</strong> ({rh.distance_to_dest_km} km from {destLabel})
                    </div>
                  ))}
                </div>
              )}

              <div className="border-t border-[var(--border-subtle)] pt-2 space-y-2 text-xs">
                <div className="font-heading uppercase text-[10px] text-[var(--text-accent)]">{t.travelExternalNav}</div>
                <div className="flex flex-wrap gap-2">
                  {(routeData.external_navigation || []).map((nav: any) => (
                    <a key={nav.provider} href={nav.url} target="_blank" rel="noreferrer" className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] px-3 py-1 font-heading uppercase text-[10px]">
                      {nav.provider} ↗
                    </a>
                  ))}
                </div>
              </div>

              <div className="border-t border-[var(--border-subtle)] pt-2 space-y-2 text-xs">
                <div className="font-heading uppercase text-[10px] text-[var(--text-accent)]">{t.travelRideHandoffs}</div>
                {(routeData.ride_handoffs || []).map((rh: any) => (
                  <div key={rh.provider} className="border border-[var(--border-subtle)] bg-[var(--surface-elevated)] p-2 space-y-1">
                    <div className="flex justify-between items-center">
                      <strong>{rh.provider}</strong>
                      <a href={rh.web_url} target="_blank" rel="noreferrer" className="font-heading uppercase text-[10px] text-[var(--text-accent)] underline">
                        Open {rh.provider} ↗
                      </a>
                    </div>
                    <p className="text-[11px] text-[var(--text-secondary)]">{rh.honest_notice}</p>
                  </div>
                ))}
              </div>
            </ParchmentCard>
          )}
        </div>
      </div>

      <VoyageTrailConnector label={t.voyageFoodTitle} variant="left-to-right" />

      {/* Expanded Traditional Food Explorer with Subregion Filters & Load More */}
      <TraditionalFoodExplorer />

      {/* Public Transport */}
      <OrnamentalDivider label={t.travelTransitHeading} />
      {transitData && (
        <ParchmentCard accent="forest" className="space-y-4">
          <ArchiveStateBanner kind="info" message={transitData.freshness_notice} />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {(transitData.stops || []).length > 0 ? (
              transitData.stops.map((st: any) => (
                <div key={st.id} className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] p-3 text-xs space-y-1">
                  <div className="flex justify-between">
                    <strong className="font-heading text-[var(--text-accent)]">{st.name}</strong>
                    <span>{st.distance_km} km</span>
                  </div>
                  <div>{st.agency_name} · <span className="uppercase">{st.feed_status.replace(/_/g, " ")}</span></div>
                  {st.interchange_info && <div className="italic text-[var(--text-secondary)]">{st.interchange_info}</div>}
                </div>
              ))
            ) : (
              <p className="text-xs text-[var(--text-secondary)]">No GTFS timetable stops ingested within 20 km yet. Use official portals below for live timings.</p>
            )}
          </div>
          <div className="flex flex-wrap gap-2 pt-1 text-xs">
            {(transitData.official_portals || []).map((op: any) => (
              <a key={op.name} href={op.url} target="_blank" rel="noreferrer" className="border border-[var(--accent-forest)] bg-[var(--surface-elevated)] px-3 py-1.5 hover:opacity-85">
                {op.name} ↗
              </a>
            ))}
          </div>
        </ParchmentCard>
      )}

      {/* Accommodations & Local Experiences */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <ParchmentCard accent="gold" className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[var(--text-accent)]">{t.travelStaysHeading}</h2>
            <select
              value={stayFilter}
              onChange={(e) => setStayFilter(e.target.value)}
              aria-label="Filter stay categories"
              className="border px-2 py-1 text-[11px]"
            >
              <option value="">All Categories</option>
              <option value="hotel">Hotels &amp; Lodges</option>
              <option value="guest_house">Guest Houses</option>
              <option value="homestay">Homestays</option>
              <option value="hostel">Hostels</option>
              <option value="ashram">Ashrams / Monasteries</option>
            </select>
          </div>
          {stayNotice && <p className="text-xs italic text-[var(--text-secondary)]">{stayNotice}</p>}
          {filteredStays.length === 0 ? (
            <p className="text-xs text-[var(--text-muted)]">Open a place in Cultural Atlas first to cache nearby Overpass hotels, homestays, hostels, and ashrams.</p>
          ) : (
            <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
              {filteredStays.map((st) => (
                <div key={st.id} className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] p-3 text-xs space-y-1">
                  <div className="flex justify-between font-bold">
                    <span>{st.name}</span>
                    <span>{st.distance_km} km</span>
                  </div>
                  <div className="uppercase text-[10px] text-[var(--text-accent)]">{st.stay_type.replace("_", " ")}</div>
                  <div className="text-[var(--text-muted)]">{st.availability_status}</div>
                  <div className="flex gap-3 pt-1">
                    {st.website && <a href={st.website} target="_blank" rel="noreferrer" className="underline text-[var(--text-accent)]">Official Site ↗</a>}
                    <a href={st.external_search_url} target="_blank" rel="noreferrer" className="underline text-[var(--text-primary)]">Check External Availability ↗</a>
                  </div>
                </div>
              ))}
            </div>
          )}
        </ParchmentCard>

        <ParchmentCard accent="terracotta" className="space-y-3">
          <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[var(--text-accent)]">{t.travelExperiencesHeading}</h2>
          {experiences && (
            <div className="space-y-2 text-xs">
              {(experiences.workshops_and_artisans || []).map((w: any) => (
                <div key={w.id} className="border border-[var(--border-subtle)] bg-[var(--surface-elevated)] p-2.5">
                  <strong>{w.title}</strong> — {w.host} ({w.contact_policy})
                </div>
              ))}
              {(experiences.heritage_walks || []).map((hw: any) => (
                <div key={hw.id} className="border border-[var(--border-subtle)] bg-[var(--surface-elevated)] p-2.5">
                  <strong>Heritage Walk:</strong> {hw.title} (~{hw.hours} hrs)
                </div>
              ))}
              {(experiences.local_cultural_venues || []).map((lv: any) => (
                <div key={lv.id} className="border border-[var(--border-subtle)] bg-[var(--surface-elevated)] p-2.5">
                  <strong>{lv.title}</strong> ({lv.category}, {lv.distance_km} km)
                </div>
              ))}
            </div>
          )}
        </ParchmentCard>
      </div>
    </div>
  );
}

export default function TravelPlannerPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-6xl p-8"><ArchiveStateBanner kind="loading" message="Preparing Travel Planner..." /></div>}>
      <TravelPlannerInner />
    </Suspense>
  );
}
