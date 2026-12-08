"use client";

import React, { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ArchiveStateBanner, AttributedImage, BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { BrassCompassIcon } from "@/components/heritage/EngravedIcons";
import { AtlasMapMarker, MapLibreAtlas } from "@/components/atlas/MapLibreAtlas";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

const TABS = ["Overview", "Foods", "History", "Culture", "Architecture", "GI Products", "Nearby", "Travel", "Gallery", "Sources"] as const;
type DossierTab = (typeof TABS)[number];

interface AutocompleteItem {
  place_id: string | null;
  slug: string | null;
  name: string;
  local_name: string;
  subtitle: string;
  category: string;
  latitude: number;
  longitude: number;
  zoom_hint: number;
  source: string;
}

function AtlasInner() {
  const { user, lang, t } = useArchive();
  const params = useSearchParams();
  const initialPlace = params.get("place") || "";

  const [query, setQuery] = useState(initialPlace);
  const [suggestions, setSuggestions] = useState<AutocompleteItem[]>([]);
  const [showDropdown, setShowDropdown] = useState(false);
  const [loadingSuggest, setLoadingSuggest] = useState(false);

  const [places, setPlaces] = useState<any[]>([]);
  const [dossier, setDossier] = useState<any | null>(null);
  const [mapZoom, setMapZoom] = useState<number>(11);
  const [radiusKm, setRadiusKm] = useState<number>(10);
  const [nearbyCat, setNearbyCat] = useState("");
  const [activeTab, setActiveTab] = useState<DossierTab>("Overview");
  const [loading, setLoading] = useState(true);
  const [searching, setSearching] = useState(false);
  const [liveGallery, setLiveGallery] = useState<any[]>([]);
  const [loadingGallery, setLoadingGallery] = useState(false);
  const [stampedPlaces, setStampedPlaces] = useState<string[]>([]);
  const [quizFeedback, setQuizFeedback] = useState<{ correct: boolean; explanation: string } | null>(null);
  const [userCoords, setUserCoords] = useState<{ lat: number; lng: number } | null>(null);
  const [userDistanceRoute, setUserDistanceRoute] = useState<{ distance_km: number; duration_minutes: number | null; provider: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const searchBoxRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (typeof window !== "undefined") {
      try {
        setStampedPlaces(JSON.parse(localStorage.getItem("archival_stamps") || "[]"));
      } catch {
        setStampedPlaces([]);
      }
    }
    const onDocClick = (e: MouseEvent) => {
      if (searchBoxRef.current && !searchBoxRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  const loadDossier = useCallback(
    async (placeIdOrSlug: string, radius = radiusKm, targetZoom = 12) => {
      setLoading(true);
      setError(null);
      setLiveGallery([]);
      setQuizFeedback(null);
      try {
        const data = await apiFetch<any>(
          `/atlas/places/${encodeURIComponent(placeIdOrSlug)}?radius_km=${radius}&lang=${lang}`,
          { skipAuth: true }
        );
        setDossier(data);
        setMapZoom(targetZoom);
      } catch (e: any) {
        setError(e.message || "Could not open place dossier.");
      } finally {
        setLoading(false);
      }
    },
    [radiusKm, lang]
  );

  useEffect(() => {
    apiFetch<{ items: any[] }>("/atlas/places", { skipAuth: true })
      .then((res) => {
        const items = res.items || [];
        setPlaces(items);
        if (initialPlace) {
          loadDossier(initialPlace, radiusKm, 12);
        } else if (items.length) {
          loadDossier(items[0].id, radiusKm, 12);
        } else {
          setLoading(false);
        }
      })
      .catch((e) => {
        setError(e.message);
        setLoading(false);
      });
  }, [initialPlace]);

  // Reload active place dossier when language switches so dynamic text localizes
  useEffect(() => {
    if (dossier?.place?.id) {
      loadDossier(dossier.place.id, radiusKm, mapZoom);
    }
  }, [lang]);

  // Debounced live autocomplete for ANY city, monument, street or district
  useEffect(() => {
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setSuggestions([]);
      return;
    }
    const timer = setTimeout(async () => {
      setLoadingSuggest(true);
      try {
        const res = await apiFetch<{ items: AutocompleteItem[] }>(
          `/atlas/autocomplete?q=${encodeURIComponent(trimmed)}&limit=8`,
          { skipAuth: true }
        );
        setSuggestions(res.items || []);
      } catch {
        setSuggestions([]);
      } finally {
        setLoadingSuggest(false);
      }
    }, 320);
    return () => clearTimeout(timer);
  }, [query]);

  // Optional distance & duration from user's location when enabled
  useEffect(() => {
    if (!userCoords || !dossier?.place) {
      setUserDistanceRoute(null);
      return;
    }
    apiFetch<{ route: { distance_km: number; duration_minutes: number | null; provider: string } }>("/travel/route", {
      method: "POST",
      skipAuth: true,
      body: JSON.stringify({
        origin_lat: userCoords.lat,
        origin_lng: userCoords.lng,
        dest_lat: dossier.place.latitude,
        dest_lng: dossier.place.longitude,
        origin_label: "My Location",
        destination_label: dossier.place.name,
        mode: "car",
      }),
    })
      .then((res) => setUserDistanceRoute(res.route))
      .catch(() => setUserDistanceRoute(null));
  }, [userCoords, dossier?.place?.id]);

  const handleSelectSuggestion = async (item: AutocompleteItem) => {
    setShowDropdown(false);
    setQuery(item.name);
    if (item.place_id) {
      setStatusMsg(`${item.name} (${item.source})`);
      await loadDossier(item.place_id, radiusKm, item.zoom_hint || 12);
      return;
    }
    setSearching(true);
    try {
      const rev = await apiFetch<{ place: any }>(
        `/atlas/reverse?lat=${item.latitude}&lng=${item.longitude}`,
        { skipAuth: true }
      );
      if (rev.place) {
        setStatusMsg(`${rev.place.name} · ${item.source}`);
        await loadDossier(rev.place.id, radiusKm, item.zoom_hint || 13);
      }
    } catch (e: any) {
      setError(e.message || "Could not open selected location.");
    } finally {
      setSearching(false);
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) return;
    setShowDropdown(false);
    setSearching(true);
    setError(null);
    try {
      const res = await apiFetch<{ items: any[]; status: string; source: string }>(
        `/atlas/search?q=${encodeURIComponent(query.trim())}`,
        { skipAuth: true }
      );
      const found = res.items || [];
      if (found.length) {
        setPlaces(found);
        setStatusMsg(`${found[0].name} · ${res.source} (${res.status})`);
        await loadDossier(found[0].id, radiusKm, 12);
      } else {
        setStatusMsg(`No geocoding matches for "${query.trim()}".`);
      }
    } catch (e: any) {
      setError(e.message || "Place search failed.");
    } finally {
      setSearching(false);
    }
  };

  const handleMapClick = async (lat: number, lng: number) => {
    try {
      const res = await apiFetch<{ place: any }>(`/atlas/reverse?lat=${lat}&lng=${lng}`, { skipAuth: true });
      if (res.place) {
        await loadDossier(res.place.id, radiusKm, 13);
        setStatusMsg(`${lat.toFixed(4)}°N, ${lng.toFixed(4)}°E`);
      }
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleUseMyLocation = () => {
    if (typeof navigator === "undefined" || !navigator.geolocation) {
      setError("Browser geolocation is unavailable on this device.");
      return;
    }
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        setUserCoords({ lat: pos.coords.latitude, lng: pos.coords.longitude });
        await handleMapClick(pos.coords.latitude, pos.coords.longitude);
      },
      () => setError("Location permission was denied or unavailable. Search by place name or click the map instead.")
    );
  };

  const fetchLiveGallery = async (kind = "monument") => {
    if (!dossier?.place?.name) return;
    setLoadingGallery(true);
    try {
      const res = await apiFetch<{ items: any[] }>(
        `/atlas/commons-images?q=${encodeURIComponent(dossier.place.name)}&kind=${kind}`,
        { skipAuth: true }
      );
      setLiveGallery(res.items || []);
    } catch {
      setLiveGallery([]);
    } finally {
      setLoadingGallery(false);
    }
  };

  const handleCollectStamp = async () => {
    if (!dossier?.place) return;
    const pid = dossier.place.id;
    const next = Array.from(new Set([...stampedPlaces, pid]));
    setStampedPlaces(next);
    if (typeof window !== "undefined") {
      localStorage.setItem("archival_stamps", JSON.stringify(next));
    }
    setStatusMsg(`${t.stampDoneBtn} — ${dossier.place.name}`);
    try {
      await apiFetch("/voyage/stamp", { method: "POST", body: JSON.stringify({ place_id: pid }) });
    } catch {
      // Guest stamp kept cleanly
    }
  };

  const handleQuizPick = async (idx: number) => {
    if (!dossier?.place) return;
    try {
      const res = await apiFetch<{ correct: boolean; explanation: string }>("/voyage/quiz", {
        method: "POST",
        body: JSON.stringify({ place_id: dossier.place.id, selected_index: idx, lang }),
      });
      setQuizFeedback({ correct: res.correct, explanation: res.explanation });
    } catch {
      setQuizFeedback(null);
    }
  };

  const handleSavePlace = async () => {
    if (!dossier?.place) return;
    try {
      await apiFetch("/atlas/saved", {
        method: "POST",
        body: JSON.stringify({ place_id: dossier.place.id, personal_note: `Saved from Cultural Atlas (${dossier.place.state})` }),
      });
      setStatusMsg(`${t.atlasSavePlace}: ${dossier.place.name}`);
    } catch (e: any) {
      setError(e.message || t.signInRequired);
    }
  };

  const markers: AtlasMapMarker[] = useMemo(() => {
    const list: AtlasMapMarker[] = [];
    if (dossier?.place) {
      list.push({
        id: dossier.place.id,
        label: dossier.place.name,
        sublabel: `${dossier.place.place_category} · ${dossier.place.state}`,
        latitude: dossier.place.latitude,
        longitude: dossier.place.longitude,
        tone: "primary",
      });
    }
    (dossier?.nearby_discovery?.nearby || []).forEach((n: any) => {
      list.push({
        id: n.id,
        label: n.name,
        sublabel: `${n.category} · ${n.distance_km} km`,
        latitude: n.latitude,
        longitude: n.longitude,
        tone: n.category === "Public transport station" ? "transit" : n.category === "Traditional eatery & local food" ? "stay" : "nearby",
      });
    });
    (dossier?.nearby_discovery?.accommodations || []).forEach((a: any) => {
      list.push({
        id: a.id,
        label: a.name,
        sublabel: `${a.stay_type.replace("_", " ")} · ${a.distance_km} km`,
        latitude: a.latitude,
        longitude: a.longitude,
        tone: "gi",
      });
    });
    return list;
  }, [dossier]);

  const place = dossier?.place;
  const nearbyList = (dossier?.nearby_discovery?.nearby || []).filter(
    (n: any) => !nearbyCat || n.category === nearbyCat
  );
  const nearbyCategories: string[] = Array.from(
    new Set((dossier?.nearby_discovery?.nearby || []).map((n: any) => String(n.category)))
  );

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border-primary)] pb-6">
        <div className="flex items-center gap-4">
          <BrassCompassIcon size={44} />
          <div>
            <WaxSealBadge label={t.atlasBadge} tone="burgundy" showEmblem />
            <h1 className="font-display text-4xl font-bold mt-1">{t.atlasTitle}</h1>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <BrassButton variant="secondary" onClick={handleUseMyLocation}>{t.atlasUseLocation}</BrassButton>
          {place && (
            <BrassButton href={`/travel?dest=${encodeURIComponent(place.name)}&lat=${place.latitude}&lng=${place.longitude}&place_id=${place.id}`} variant="primary">
              {t.atlasPlanJourney}
            </BrassButton>
          )}
        </div>
      </div>

      {/* Global Search + Live Debounced Autocomplete */}
      <ParchmentCard accent="gold" className="space-y-3 overflow-visible relative z-20">
        <div ref={searchBoxRef} className="relative">
          <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-3">
            <div className="relative flex-1">
              <input
                value={query}
                onFocus={() => setShowDropdown(true)}
                onChange={(e) => {
                  setQuery(e.target.value);
                  setShowDropdown(true);
                }}
                placeholder={t.atlasAutocompleteHint}
                aria-label={t.atlasSearchPlaceholder}
                className="w-full border border-[var(--input-border)] bg-[var(--input-bg)] px-3 py-2 text-sm"
              />
              {showDropdown && query.trim().length >= 2 && (
                <div className="absolute left-0 right-0 top-full mt-1 border border-[var(--border-primary)] bg-[var(--surface-card)] shadow-ledger z-50 max-h-72 overflow-y-auto">
                  {loadingSuggest ? (
                    <div className="px-3 py-2 text-xs italic text-[var(--text-muted)]">{t.atlasSearchingMap}</div>
                  ) : suggestions.length === 0 ? (
                    <div className="px-3 py-2 text-xs text-[var(--text-muted)]">{t.atlasNoSuggestions}</div>
                  ) : (
                    suggestions.map((sg, idx) => (
                      <button
                        key={`${sg.name}-${idx}`}
                        type="button"
                        onClick={() => handleSelectSuggestion(sg)}
                        className="w-full text-left border-b border-[var(--border-subtle)] px-3 py-2 hover:bg-[var(--surface-elevated)] flex justify-between items-center gap-3 text-xs"
                      >
                        <div>
                          <div className="font-bold text-[var(--text-heading)]">
                            {sg.name} {sg.local_name ? `(${sg.local_name})` : ""}
                          </div>
                          <div className="text-[11px] text-[var(--text-secondary)]">
                            {sg.subtitle || `${sg.latitude.toFixed(3)}°N, ${sg.longitude.toFixed(3)}°E`}
                          </div>
                        </div>
                        <span className="shrink-0 font-mono text-[10px] uppercase text-[var(--text-accent)]">
                          {sg.category}
                        </span>
                      </button>
                    ))
                  )}
                </div>
              )}
            </div>

            <select
              value={radiusKm}
              onChange={(e) => {
                const r = Number(e.target.value);
                setRadiusKm(r);
                if (place) loadDossier(place.id, r, mapZoom);
              }}
              aria-label="Search radius"
              className="border px-3 py-2 text-xs"
            >
              <option value={2}>2 km</option>
              <option value={5}>5 km</option>
              <option value={10}>10 km</option>
              <option value={25}>25 km</option>
            </select>
            <BrassButton type="submit" disabled={searching}>
              {searching ? t.atlasLocating : t.atlasLocateBtn}
            </BrassButton>
          </form>
        </div>

        {places.length > 0 && (
          <div className="flex flex-wrap gap-2 pt-1">
            {places.slice(0, 10).map((p) => (
              <button
                key={p.id}
                onClick={() => loadDossier(p.id, radiusKm, 12)}
                className={`border px-2.5 py-1 text-xs font-sans ${
                  place?.id === p.id
                    ? "border-[var(--accent-gold)] bg-[var(--btn-primary-bg)] text-[var(--btn-primary-text)]"
                    : "border-[var(--border-primary)] bg-[var(--surface-elevated)]"
                }`}
              >
                {p.name}{p.state ? `, ${p.state}` : ""}
              </button>
            ))}
          </div>
        )}
      </ParchmentCard>

      {statusMsg && <ArchiveStateBanner kind="info" message={statusMsg} />}
      {error && <ArchiveStateBanner kind="error" message={error} />}

      {/* Map + Selected Location Dossier */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-6 space-y-2">
          <MapLibreAtlas
            center={place ? [place.longitude, place.latitude] : [79.1318, 10.7828]}
            zoom={mapZoom}
            markers={markers}
            onSelectMapPoint={handleMapClick}
          />
          <div className="flex flex-wrap gap-3 text-[11px] font-sans text-[var(--text-secondary)]">
            <span>● Selected Place</span>
            <span>● Nearby Attractions</span>
            <span>● Food &amp; Stays</span>
            <span>● Rail &amp; Bus Stops</span>
          </div>
          {userDistanceRoute && place && (
            <div className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] px-3 py-2 text-xs">
              <strong>{t.atlasDistanceFromYou} ({place.name}):</strong> {userDistanceRoute.distance_km} km
              {userDistanceRoute.duration_minutes ? ` (~${Math.round(userDistanceRoute.duration_minutes)} min)` : ""}
              <span className="ml-2 text-[var(--text-muted)]">({userDistanceRoute.provider})</span>
            </div>
          )}
        </div>

        <div className="lg:col-span-6">
          {loading ? (
            <ArchiveStateBanner kind="loading" message={t.loadingText} />
          ) : place ? (
            <ParchmentCard accent="burgundy" className="space-y-4">
              <div className="flex flex-wrap justify-between items-start gap-2">
                <div>
                  <WaxSealBadge label={place.verification_status} tone="forest" />
                  <h2 className="font-display text-3xl font-bold mt-1">
                    {place.name} {place.local_name && <span className="text-[var(--text-accent)]">({place.local_name})</span>}
                  </h2>
                  <p className="font-sans text-xs text-[var(--text-secondary)]">
                    {[place.district, place.state, place.country].filter(Boolean).join(" · ")} · {place.latitude.toFixed(4)}°N, {place.longitude.toFixed(4)}°E
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <BrassButton
                    variant={stampedPlaces.includes(place.id) ? "secondary" : "primary"}
                    onClick={handleCollectStamp}
                    className="px-3 py-1.5 text-[11px]"
                  >
                    {stampedPlaces.includes(place.id) ? t.stampDoneBtn : t.collectStampBtn}
                  </BrassButton>
                  {user && (
                    <BrassButton variant="secondary" onClick={handleSavePlace} className="px-3 py-1.5 text-[11px]">
                      {t.atlasSavePlace}
                    </BrassButton>
                  )}
                </div>
              </div>

              <div className="flex flex-wrap gap-1 border-b border-[var(--border-subtle)] pb-2">
                {TABS.map((tb) => {
                  const tabLabel: Record<DossierTab, string> = {
                    Overview: t.atlasTabOverview,
                    Foods: t.atlasTabFoods,
                    History: t.atlasTabHistory,
                    Culture: t.atlasTabCulture,
                    Architecture: t.atlasTabArchitecture,
                    "GI Products": t.atlasTabGI,
                    Nearby: t.atlasTabNearby,
                    Travel: t.atlasTabTravel,
                    Gallery: t.atlasTabGallery,
                    Sources: t.atlasTabSources,
                  };
                  return (
                    <button
                      key={tb}
                      onClick={() => setActiveTab(tb)}
                      className={`px-2.5 py-1 text-[11px] font-heading uppercase tracking-wider border ${
                        activeTab === tb
                          ? "border-[var(--accent-gold)] bg-[var(--btn-primary-bg)] text-[var(--btn-primary-text)]"
                          : "border-transparent bg-[var(--surface-elevated)]"
                      }`}
                    >
                      {tabLabel[tb]}
                    </button>
                  );
                })}
              </div>

              <div className="text-sm space-y-3 min-h-[240px]">
                {activeTab === "Overview" && (
                  <div className="space-y-3">
                    {place.gallery?.[0] && (
                      <AttributedImage
                        imageUrl={place.gallery[0].image_url}
                        sourcePageUrl={place.gallery[0].source_page_url}
                        creator={place.gallery[0].creator}
                        license={place.gallery[0].license}
                        caption={place.gallery[0].caption}
                        alt={place.name}
                        provider={place.gallery[0].provider}
                      />
                    )}
                    <p className="font-body">{place.cultural_significance || place.historical_background || "Location geocoded via OpenStreetMap. Explore Nearby, Foods, or History tabs for mapped context."}</p>
                    {dossier.highlight && (
                      <div className="border border-dashed border-[var(--accent-gold)] bg-[var(--surface-elevated)] p-3 text-xs space-y-2">
                        <div className="font-heading uppercase text-[10px] text-[var(--text-accent)]">
                          {t.hiddenGemLabel}: {dossier.highlight.hidden_gem_name}
                        </div>
                        <p className="font-annotation italic">{dossier.highlight.curiosity_fact}</p>
                        <details>
                          <summary className="cursor-pointer font-heading text-[10px] uppercase text-[var(--text-accent)]">
                            {t.quizHeader} +
                          </summary>
                          <div className="mt-2 space-y-1.5">
                            <p className="font-semibold">{dossier.highlight.quiz_question}</p>
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
                              {(dossier.highlight.quiz_options || []).map((opt: string, i: number) => (
                                <button
                                  key={i}
                                  type="button"
                                  onClick={() => handleQuizPick(i)}
                                  className="border border-[var(--border-primary)] bg-[var(--surface-card)] px-2 py-1 text-left hover:border-[var(--accent-gold)]"
                                >
                                  {opt}
                                </button>
                              ))}
                            </div>
                            {quizFeedback && (
                              <p className="text-[11px] font-semibold text-[var(--text-accent)]">
                                {quizFeedback.correct ? t.quizVerifiedWin : t.quizVerifiedTry} {quizFeedback.explanation}
                              </p>
                            )}
                          </div>
                        </details>
                      </div>
                    )}
                  </div>
                )}

                {activeTab === "Foods" && (
                  <div className="space-y-3">
                    {(dossier.regional_foods || []).length > 0 ? (
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 max-h-96 overflow-y-auto pr-1">
                        {dossier.regional_foods.map((fd: any) => (
                          <div key={fd.id} className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] p-3 space-y-2 text-xs">
                            {fd.image?.image_url && (
                              <AttributedImage
                                imageUrl={fd.image.image_url}
                                sourcePageUrl={fd.image.source_page_url}
                                creator={fd.image.creator}
                                license={fd.image.license}
                                caption={fd.name}
                                alt={fd.name}
                                provider={fd.image.provider}
                              />
                            )}
                            <div className="font-display text-lg font-bold">{fd.name}</div>
                            <p className="font-body text-[var(--text-secondary)]">{fd.short_description}</p>
                            {fd.ingredients?.length > 0 && (
                              <div><strong>{t.foodIngredients}:</strong> {fd.ingredients.join(", ")}</div>
                            )}
                            {fd.speciality_note && (
                              <div><strong>{t.foodSpeciality}:</strong> {fd.speciality_note}</div>
                            )}
                            {(fd.iconic_venues || []).slice(0, 2).map((v: any, idx: number) => (
                              <div key={idx} className="text-[11px] text-[var(--text-accent)]">
                                • <strong>{v.name}</strong> — {v.note}
                              </div>
                            ))}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs italic text-[var(--text-muted)]">
                        Explore the Nearby tab under &ldquo;Traditional eatery &amp; local food&rdquo; for mapped eateries near {place.name}.
                      </p>
                    )}
                  </div>
                )}

                {activeTab === "History" && (
                  <div className="space-y-2">
                    {place.historical_background && <p className="font-body text-sm">{place.historical_background}</p>}
                    {(dossier.historical_records || []).map((hr: any) => (
                      <div key={hr.id} className="border-l-2 border-[var(--accent-burgundy)] pl-3 text-xs">
                        <strong>{hr.title}</strong> ({hr.period_label}) — {hr.summary}
                      </div>
                    ))}
                  </div>
                )}

                {activeTab === "Culture" && (
                  <div className="space-y-2">
                    {(dossier.linked_modules?.cultural_records || []).map((cr: any) => (
                      <div key={cr.id} className="border border-[var(--border-subtle)] p-2 text-xs flex justify-between">
                        <span><strong>{cr.name}</strong> ({cr.category})</span>
                        <Link href={`/culture/${cr.id}`} className="text-[var(--text-accent)] underline">{t.navExplore}</Link>
                      </div>
                    ))}
                    {(dossier.linked_modules?.skills || []).map((sk: any) => (
                      <div key={sk.id} className="border border-[var(--border-subtle)] p-2 text-xs flex justify-between">
                        <span><strong>{t.prodSkillFossil}:</strong> {sk.name}</span>
                        <Link href={`/skills/${sk.id}`} className="text-[var(--text-accent)] underline">{t.navExplore}</Link>
                      </div>
                    ))}
                  </div>
                )}

                {activeTab === "Architecture" && (
                  <div className="space-y-2">
                    <p className="font-body text-sm">{place.architectural_style || "Style not yet catalogued."}</p>
                    {(dossier.linked_modules?.heritage_sites || []).map((hs: any) => (
                      <div key={hs.id} className="border border-[var(--border-subtle)] p-2 text-xs flex justify-between">
                        <span><strong>{hs.name}</strong> ({hs.historical_period}) · {hs.distance_km} km</span>
                        <Link href={`/heritage/${hs.id}`} className="text-[var(--text-accent)] underline">3D View →</Link>
                      </div>
                    ))}
                  </div>
                )}

                {activeTab === "GI Products" && (
                  <div className="space-y-2">
                    {(dossier.linked_modules?.gi_products || []).map((g: any) => (
                      <div key={g.id} className="border border-[var(--accent-gold)] bg-[var(--surface-elevated)] p-3 text-xs space-y-1">
                        <div className="flex justify-between">
                          <strong>{g.name}</strong>
                          <WaxSealBadge label={`App #${g.application_number}`} tone="bronze" />
                        </div>
                        <p className="italic text-[var(--text-secondary)]">{g.regional_association_note}</p>
                        <Link href={`/gi?highlight=${g.slug}`} className="text-[var(--text-accent)] underline font-heading uppercase text-[11px]">
                          {t.navExplore} →
                        </Link>
                      </div>
                    ))}
                  </div>
                )}

                {activeTab === "Nearby" && (
                  <div className="space-y-3">
                    <div className="flex flex-wrap justify-between items-center gap-2">
                      <select value={nearbyCat} onChange={(e) => setNearbyCat(e.target.value)} className="border px-2 py-1 text-xs">
                        <option value="">All Nearby Categories ({nearbyList.length})</option>
                        {nearbyCategories.map((c) => <option key={c} value={c}>{c}</option>)}
                      </select>
                      <span className="text-[11px] text-[var(--text-muted)]">OpenStreetMap Overpass ({dossier.nearby_discovery.status})</span>
                    </div>
                    <div className="max-h-64 overflow-y-auto space-y-2 pr-1">
                      {nearbyList.map((n: any) => (
                        <div key={n.id} className="border border-[var(--border-subtle)] bg-[var(--surface-elevated)] p-2.5 text-xs">
                          <div className="flex justify-between font-semibold">
                            <span>{n.name}</span>
                            <span className="text-[var(--text-accent)]">{n.distance_km} km</span>
                          </div>
                          <div className="text-[11px] text-[var(--text-secondary)]">{n.category} · {n.opening_hours}</div>
                          <a
                            href={`https://www.openstreetmap.org/?mlat=${n.latitude}&mlon=${n.longitude}`}
                            target="_blank"
                            rel="noreferrer"
                            className="text-[11px] text-[var(--text-accent)] underline"
                          >
                            OpenStreetMap ↗
                          </a>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {activeTab === "Travel" && (
                  <div className="space-y-3 text-xs">
                    <p>
                      Mapped stays within {radiusKm} km: <strong>{(dossier.nearby_discovery?.accommodations || []).length}</strong>
                    </p>
                    <BrassButton href={`/travel?dest=${encodeURIComponent(place.name)}&lat=${place.latitude}&lng=${place.longitude}&place_id=${place.id}`}>
                      {t.atlasPlanJourney}
                    </BrassButton>
                  </div>
                )}

                {activeTab === "Gallery" && (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-sans text-xs text-[var(--text-muted)]">
                        Wikimedia Commons, The Met &amp; Smithsonian Open Access
                      </span>
                      <BrassButton variant="secondary" onClick={() => fetchLiveGallery("monument")} disabled={loadingGallery} className="px-3 py-1 text-[11px]">
                        {loadingGallery ? t.loadingText : "Fetch Museum & Commons Photos"}
                      </BrassButton>
                    </div>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 max-h-80 overflow-y-auto pr-1">
                      {[...(place.gallery || []), ...liveGallery].map((img: any, idx: number) => (
                        <AttributedImage
                          key={idx}
                          imageUrl={img.image_url}
                          sourcePageUrl={img.source_page_url}
                          creator={img.creator}
                          license={img.license}
                          caption={img.caption}
                          alt={img.caption || place.name}
                          provider={img.provider}
                        />
                      ))}
                    </div>
                  </div>
                )}

                {activeTab === "Sources" && (
                  <div className="space-y-2 text-xs">
                    <p><strong>{t.sourceRefLabel}:</strong> {place.source_name}</p>
                    {place.source_url && (
                      <p><a href={place.source_url} target="_blank" rel="noreferrer" className="text-[var(--text-accent)] underline break-all">{place.source_url}</a></p>
                    )}
                    <p className="text-[var(--text-muted)]">{new Date(place.retrieved_at).toLocaleString()}</p>
                  </div>
                )}
              </div>
            </ParchmentCard>
          ) : (
            <ArchiveStateBanner kind="empty" message={t.atlasAutocompleteHint} />
          )}
        </div>
      </div>
    </div>
  );
}

export default function CulturalAtlasPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-6xl p-8"><ArchiveStateBanner kind="loading" message="Opening Cultural Atlas..." /></div>}>
      <AtlasInner />
    </Suspense>
  );
}
