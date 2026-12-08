"use client";

import React, { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  ArchiveStateBanner,
  AttributedImage,
  BrassButton,
  OrnamentalDivider,
  ParchmentCard,
  WaxSealBadge,
} from "@/components/heritage/Primitives";
import { HandcraftedVesselIcon, BrassCompassIcon } from "@/components/heritage/EngravedIcons";
import { AtlasMapMarker, MapLibreAtlas } from "@/components/atlas/MapLibreAtlas";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

interface GIProductItem {
  id: string;
  slug: string;
  name: string;
  official_name: string;
  display_name: string;
  tamil_name: string;
  alternate_names: string[];
  category: string;
  state: string;
  district: string;
  geographical_region: string;
  geographical_area: string;
  latitude: number | null;
  longitude: number | null;
  boundary_geojson: any;
  description: string;
  detailed_description: string;
  traditional_method: string;
  geographical_characteristics: string;
  historical_evolution: string;
  communities_involved: string;
  materials: string[];
  current_challenges: string;
  verification_status: string;
  is_registered: boolean;
  primary_image?: {
    image_url?: string;
    source_page_url?: string;
    creator?: string;
    license?: string;
    caption?: string;
    provider?: string;
  };
  image_gallery?: Array<{
    image_url?: string;
    source_page_url?: string;
    creator?: string;
    license?: string;
    caption?: string;
    provider?: string;
  }>;
  secondary_sources?: string[];
  registration: {
    application_number: string;
    certificate_number: string;
    filing_date: string;
    registration_date: string;
    registration_status: string;
    is_registered: boolean;
    applicant_name: string;
    official_reference_url: string;
  };
  while_you_are_here?: {
    heritage_places: Array<any>;
    nearby_attractions: Array<any>;
    traditional_foods: Array<any>;
    other_gi_products: Array<any>;
    artisan_skills: Array<any>;
    nearby_stays: Array<any>;
  };
}

interface AutocompleteSuggestion {
  id: string;
  slug: string;
  name: string;
  display_name: string;
  tamil_name: string;
  district: string;
  state: string;
  category: string;
  application_number: string;
  is_registered: boolean;
  registration_status: string;
  image_url: string;
}

interface DistrictDossier {
  district: string;
  center: { latitude?: number | null; longitude?: number | null };
  gi_count: number;
  gi_products: GIProductItem[];
  nearby_gi_products: Array<GIProductItem & { distance_km?: number }>;
  heritage_places: Array<any>;
  regional_foods: Array<any>;
  traditional_skills: Array<any>;
}

const FEATURED_DISTRICTS = [
  "Thanjavur",
  "Madurai",
  "Kanchipuram",
  "The Nilgiris",
  "Tuticorin",
  "Kanniyakumari",
  "Erode",
  "Dindigul",
  "Sivaganga",
  "Coimbatore",
  "Salem",
  "Tirunelveli",
  "Tiruchirappalli",
  "Cuddalore",
  "Virudhunagar",
];

const YEARS_LIST = ["2025", "2024", "2023", "2022", "2021", "2020", "2019", "2018", "2013", "2009", "2008", "2007", "2005"];

function GIThumbnail({
  src,
  alt,
  className = "",
  iconSize = 32,
}: {
  src?: string;
  alt: string;
  className?: string;
  iconSize?: number;
}) {
  const [failed, setFailed] = useState(false);
  if (!src || failed) {
    return (
      <div className={`flex items-center justify-center bg-[var(--surface-elevated)] ${className}`}>
        <HandcraftedVesselIcon size={iconSize} />
      </div>
    );
  }
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={src}
      alt={alt}
      referrerPolicy="no-referrer"
      onError={() => setFailed(true)}
      className={className}
    />
  );
}

function GIExplorerContent() {
  const { t, lang } = useArchive();
  const sp = useSearchParams();

  // Catalogue & filters state
  const [stateScope, setStateScope] = useState<"Tamil Nadu" | "all">("Tamil Nadu");
  const [category, setCategory] = useState<string>("all");
  const [districtFilter, setDistrictFilter] = useState<string>("all");
  const [statusFilter, setStatusFilter] = useState<"all" | "registered" | "pending">("all");
  const [yearFilter, setYearFilter] = useState<string>("all");
  const [searchInput, setSearchInput] = useState<string>("");
  const [activeQuery, setActiveQuery] = useState<string>("");

  const [categoryMeta, setCategoryMeta] = useState<{
    categories: string[];
    counts: Record<string, number>;
    districts: string[];
    total_tamil_nadu: number;
    total_all: number;
  }>({
    categories: [
      "Handicrafts",
      "Fabrics and Textiles",
      "Agricultural Products",
      "Food Stuff",
      "Manufactured Products",
    ],
    counts: {},
    districts: [],
    total_tamil_nadu: 74,
    total_all: 76,
  });

  const [products, setProducts] = useState<GIProductItem[]>([]);
  const [totalProducts, setTotalProducts] = useState<number>(0);
  const [hasMore, setHasMore] = useState<boolean>(false);
  const [nextOffset, setNextOffset] = useState<number | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [loadingMore, setLoadingMore] = useState<boolean>(false);
  const [error, setError] = useState<string>("");

  // Autocomplete dropdown
  const [suggestions, setSuggestions] = useState<AutocompleteSuggestion[]>([]);
  const [showDropdown, setShowDropdown] = useState<boolean>(false);
  const searchBoxRef = useRef<HTMLDivElement | null>(null);

  // Selected individual Discovery Profile + accordion state
  const [selectedProfile, setSelectedProfile] = useState<GIProductItem | null>(null);
  const [loadingProfile, setLoadingProfile] = useState<boolean>(false);
  const [openStoryTab, setOpenStoryTab] = useState<string>("origin");
  const profileSectionRef = useRef<HTMLDivElement | null>(null);

  // Map & District Intelligence state
  const [mapMarkers, setMapMarkers] = useState<AtlasMapMarker[]>([]);
  const [mapCenter, setMapCenter] = useState<[number, number]>([78.65, 10.95]);
  const [mapZoom, setMapZoom] = useState<number>(6.4);
  const [selectedDistrict, setSelectedDistrict] = useState<string>("");
  const [districtDossier, setDistrictDossier] = useState<DistrictDossier | null>(null);
  const [loadingDistrict, setLoadingDistrict] = useState<boolean>(false);
  const mapSectionRef = useRef<HTMLDivElement | null>(null);

  // Close autocomplete dropdown on outside click
  useEffect(() => {
    const onDocClick = (ev: MouseEvent) => {
      if (searchBoxRef.current && !searchBoxRef.current.contains(ev.target as Node)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  // Initial metadata & map pins
  useEffect(() => {
    apiFetch<any>("/gi/categories", { skipAuth: true })
      .then((res) => setCategoryMeta(res))
      .catch(() => {});
  }, []);

  useEffect(() => {
    const params = new URLSearchParams({ lang });
    if (category !== "all") params.set("category", category);
    if (statusFilter !== "all") params.set("status_filter", statusFilter);
    apiFetch<{ items: any[] }>(`/gi/map?${params.toString()}`, { skipAuth: true })
      .then((res) => {
        const list: AtlasMapMarker[] = (res.items || []).map((m) => ({
          id: m.slug || m.id,
          label: `${m.display_name || m.name} (#${m.application_number || "GI"})`,
          sublabel: `${m.district}, ${m.state} · ${m.is_registered ? "Registered" : m.registration_status}`,
          latitude: m.latitude,
          longitude: m.longitude,
          tone: selectedProfile?.slug === m.slug ? "primary" : m.is_registered ? "gi" : "stay",
        }));
        setMapMarkers(list);
      })
      .catch(() => {});
  }, [category, statusFilter, lang, selectedProfile?.slug]);

  // Fetch catalogue page
  const loadCatalogue = useCallback(
    async (offsetVal: number, append: boolean) => {
      if (append) setLoadingMore(true);
      else setLoading(true);
      setError("");
      try {
        const qParams = new URLSearchParams({
          limit: "12",
          offset: String(offsetVal),
          lang,
        });
        if (stateScope !== "all") qParams.set("state", stateScope);
        if (category !== "all") qParams.set("category", category);
        if (districtFilter !== "all") qParams.set("district", districtFilter);
        if (statusFilter !== "all") qParams.set("status_filter", statusFilter);
        if (yearFilter !== "all") qParams.set("year", yearFilter);
        if (activeQuery.trim()) qParams.set("q", activeQuery.trim());

        const res = await apiFetch<{
          items: GIProductItem[];
          total: number;
          has_more: boolean;
          next_offset: number | null;
        }>(`/gi/products?${qParams.toString()}`, { skipAuth: true });

        setProducts((prev) => (append ? [...prev, ...(res.items || [])] : res.items || []));
        setTotalProducts(res.total || 0);
        setHasMore(Boolean(res.has_more));
        setNextOffset(res.next_offset ?? null);
      } catch (err: any) {
        setError(err?.message || "Failed to load Geographical Indications catalog.");
      } finally {
        setLoading(false);
        setLoadingMore(false);
      }
    },
    [stateScope, category, districtFilter, statusFilter, yearFilter, activeQuery, lang]
  );

  useEffect(() => {
    loadCatalogue(0, false);
  }, [loadCatalogue]);

  // Live Autocomplete lookup
  useEffect(() => {
    const trimmed = searchInput.trim();
    if (trimmed.length < 2) {
      setSuggestions([]);
      return;
    }
    const timer = setTimeout(() => {
      apiFetch<{ suggestions: AutocompleteSuggestion[] }>(
        `/gi/autocomplete?q=${encodeURIComponent(trimmed)}&lang=${lang}&limit=8`,
        { skipAuth: true }
      )
        .then((res) => setSuggestions(res.suggestions || []))
        .catch(() => setSuggestions([]));
    }, 180);
    return () => clearTimeout(timer);
  }, [searchInput, lang]);

  const openProfile = useCallback(
    async (idOrSlug: string, scrollIntoView = true) => {
      setLoadingProfile(true);
      setShowDropdown(false);
      try {
        const res = await apiFetch<GIProductItem>(
          `/gi/products/${encodeURIComponent(idOrSlug)}?lang=${lang}`,
          { skipAuth: true }
        );
        setSelectedProfile(res);
        setOpenStoryTab("origin");
        if (res.latitude && res.longitude) {
          setMapCenter([res.longitude, res.latitude]);
          setMapZoom(9.8);
        }
        if (scrollIntoView) {
          setTimeout(() => profileSectionRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
        }
      } catch {
        // Ignore transient lookup failure
      } finally {
        setLoadingProfile(false);
      }
    },
    [lang]
  );

  const openDistrict = useCallback(
    async (dtName: string, cLat?: number, cLng?: number) => {
      setSelectedDistrict(dtName);
      setLoadingDistrict(true);
      if (cLat && cLng) {
        setMapCenter([cLng, cLat]);
        setMapZoom(8.8);
      }
      try {
        const qp = new URLSearchParams({ lang });
        if (cLat !== undefined && cLng !== undefined) {
          qp.set("lat", String(cLat));
          qp.set("lng", String(cLng));
        }
        const res = await apiFetch<DistrictDossier>(
          `/gi/districts/${encodeURIComponent(dtName)}?${qp.toString()}`,
          { skipAuth: true }
        );
        setDistrictDossier(res);
        if (!cLat && res.center?.latitude && res.center?.longitude) {
          setMapCenter([res.center.longitude, res.center.latitude]);
          setMapZoom(8.8);
        }
      } catch {
        setDistrictDossier(null);
      } finally {
        setLoadingDistrict(false);
      }
    },
    [lang]
  );

  // Check URL query params (?slug= or ?q= or ?district=) on first load
  useEffect(() => {
    const slugParam = sp.get("slug");
    const qParam = sp.get("q");
    const distParam = sp.get("district");
    if (slugParam) {
      openProfile(slugParam, false);
    } else if (qParam) {
      setSearchInput(qParam);
      setActiveQuery(qParam);
    }
    if (distParam) {
      openDistrict(distParam);
    }
  }, [sp, openProfile, openDistrict]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setActiveQuery(searchInput.trim());
    setShowDropdown(false);
  };

  const resetAllFilters = () => {
    setStateScope("Tamil Nadu");
    setCategory("all");
    setDistrictFilter("all");
    setStatusFilter("all");
    setYearFilter("all");
    setSearchInput("");
    setActiveQuery("");
  };

  const catLabel = (rawCat: string) => {
    if (rawCat === "Handicrafts") return t.giCategoryHandicrafts;
    if (rawCat === "Fabrics and Textiles") return t.giCategoryTextiles;
    if (rawCat === "Agricultural Products") return t.giCategoryAgri;
    if (rawCat === "Food Stuff") return t.giCategoryFood;
    if (rawCat === "Manufactured Products") return t.giCategoryManufactured;
    return rawCat;
  };

  const statusTone = (isReg: boolean, statusText: string) => {
    if (isReg) return "forest" as const;
    if ((statusText || "").toLowerCase().includes("opposed")) return "burgundy" as const;
    return "bronze" as const;
  };

  const districtsCombined = useMemo(() => {
    const set = new Set<string>([...FEATURED_DISTRICTS, ...(categoryMeta.districts || [])]);
    return Array.from(set).sort();
  }, [categoryMeta.districts]);

  return (
    <div className="space-y-8">
      {/* Header Banner */}
      <ParchmentCard accent="burgundy" className="p-6 md:p-8">
        <div className="flex flex-wrap items-start justify-between gap-6">
          <div className="max-w-3xl">
            <div className="mb-3 flex flex-wrap items-center gap-2">
              <WaxSealBadge label={t.giTotalVaultBadge} tone="burgundy" showEmblem />
              <WaxSealBadge label={`${categoryMeta.total_tamil_nadu || 74} Tamil Nadu GIs`} tone="forest" />
              <WaxSealBadge label="38 Interactive Districts" tone="bronze" />
            </div>
            <h1 className="font-display text-3xl font-bold text-[var(--text-primary)] md:text-4xl">
              {t.linkGI}
            </h1>
            <p className="mt-2 font-serif text-base leading-relaxed text-[var(--text-secondary)]">
              {t.giHeroDesc}
            </p>
          </div>

          <div className="grid grid-cols-2 gap-2.5 text-center sm:grid-cols-2">
            <div className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] px-4 py-2.5">
              <div className="font-display text-2xl font-bold text-[var(--accent-burgundy)]">
                {categoryMeta.total_tamil_nadu || 74}
              </div>
              <div className="font-ui text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                Tamil Nadu GIs
              </div>
            </div>
            <div className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] px-4 py-2.5">
              <div className="font-display text-2xl font-bold text-[var(--accent-forest)]">38</div>
              <div className="font-ui text-[10px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                Clickable Districts
              </div>
            </div>
          </div>
        </div>

        {/* Prominent Autocomplete Search Bar */}
        <div ref={searchBoxRef} className="relative mt-6">
          <form onSubmit={handleSearchSubmit} className="flex flex-col gap-2.5 sm:flex-row">
            <div className="relative flex-1">
              <input
                type="search"
                value={searchInput}
                onFocus={() => setShowDropdown(true)}
                onChange={(e) => {
                  setSearchInput(e.target.value);
                  setShowDropdown(true);
                  if (!e.target.value.trim()) setActiveQuery("");
                }}
                placeholder={t.giTreasureSearchPlaceholder}
                aria-label="Search Geographical Indications"
                className="w-full border-2 border-[var(--border-primary)] bg-[var(--surface-paper)] px-4 py-3 font-serif text-base text-[var(--text-primary)] shadow-sm focus:border-[var(--accent-burgundy)] focus:outline-none"
              />
              {showDropdown && searchInput.trim().length >= 2 && (
                <div className="absolute left-0 right-0 top-full z-40 mt-1 max-h-96 overflow-y-auto border-2 border-[var(--border-primary)] bg-[var(--surface-paper)] shadow-2xl">
                  {suggestions.length === 0 ? (
                    <div className="px-4 py-3 font-ui text-xs text-[var(--text-muted)]">
                      Press Search to query full archive for &ldquo;{searchInput.trim()}&rdquo;
                    </div>
                  ) : (
                    suggestions.map((sug) => (
                      <button
                        key={sug.id}
                        type="button"
                        onClick={() => {
                          setSearchInput(sug.name);
                          setActiveQuery(sug.name);
                          openProfile(sug.slug);
                        }}
                        className="flex w-full items-center gap-3 border-b border-[var(--border-subtle)] px-3.5 py-2.5 text-left transition-colors hover:bg-[var(--surface-elevated)]"
                      >
                        {sug.image_url ? (
                          // eslint-disable-next-line @next/next/no-img-element
                          <img
                            src={sug.image_url}
                            alt={sug.name}
                            className="h-11 w-14 shrink-0 border border-[var(--border-subtle)] object-cover"
                          />
                        ) : (
                          <div className="flex h-11 w-14 shrink-0 items-center justify-center border border-[var(--border-subtle)] bg-[var(--surface-elevated)]">
                            <HandcraftedVesselIcon size={20} />
                          </div>
                        )}
                        <div className="min-w-0 flex-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-display text-sm font-bold text-[var(--text-primary)]">
                              {sug.display_name || sug.name}
                            </span>
                            {sug.tamil_name && (
                              <span className="font-serif text-xs text-[var(--accent-terracotta)]">
                                {sug.tamil_name}
                              </span>
                            )}
                          </div>
                          <div className="mt-0.5 flex flex-wrap items-center gap-2 font-ui text-[11px] text-[var(--text-muted)]">
                            <span>{sug.district}</span>
                            <span>·</span>
                            <span>{catLabel(sug.category)}</span>
                            <span>·</span>
                            <span>App #{sug.application_number || "GI"}</span>
                          </div>
                        </div>
                        <span
                          className={`shrink-0 border px-2 py-0.5 font-ui text-[10px] font-bold uppercase ${
                            sug.is_registered
                              ? "border-[var(--accent-forest)] bg-[var(--accent-forest)]/15 text-[var(--accent-forest)]"
                              : "border-[#B28A45] bg-[#B28A45]/20 text-[var(--accent-burgundy)]"
                          }`}
                        >
                          {sug.is_registered ? "Registered" : "Pending / Review"}
                        </span>
                      </button>
                    ))
                  )}
                </div>
              )}
            </div>
            <BrassButton type="submit" variant="primary">
              {t.giSearchActionBtn}
            </BrassButton>
            <BrassButton
              type="button"
              variant="secondary"
              onClick={() => mapSectionRef.current?.scrollIntoView({ behavior: "smooth" })}
            >
              {t.giMapJumpBtn}
            </BrassButton>
          </form>

          {/* Filter Pills & Controls */}
          <div className="mt-4 flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setCategory("all")}
              className={`border px-3 py-1.5 font-ui text-xs font-semibold transition-colors ${
                category === "all"
                  ? "border-[var(--accent-burgundy)] bg-[var(--accent-burgundy)] text-[#F8EFDA]"
                  : "border-[var(--border-primary)] bg-[var(--surface-elevated)] text-[var(--text-primary)] hover:border-[var(--accent-burgundy)]"
              }`}
            >
              {t.giCategoryAll} ({stateScope === "Tamil Nadu" ? categoryMeta.total_tamil_nadu || 74 : categoryMeta.total_all || 76})
            </button>
            {(categoryMeta.categories || []).map((c) => (
              <button
                key={c}
                type="button"
                onClick={() => setCategory(c)}
                className={`border px-3 py-1.5 font-ui text-xs font-semibold transition-colors ${
                  category === c
                    ? "border-[var(--accent-burgundy)] bg-[var(--accent-burgundy)] text-[#F8EFDA]"
                    : "border-[var(--border-primary)] bg-[var(--surface-elevated)] text-[var(--text-primary)] hover:border-[var(--accent-burgundy)]"
                }`}
              >
                {catLabel(c)} ({categoryMeta.counts?.[c] ?? 0})
              </button>
            ))}
          </div>

          <div className="mt-3 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
            <select
              aria-label="Filter by State Scope"
              value={stateScope}
              onChange={(e) => setStateScope(e.target.value as "Tamil Nadu" | "all")}
              className="border border-[var(--border-primary)] bg-[var(--surface-paper)] px-3 py-2 font-ui text-xs text-[var(--text-primary)]"
            >
              <option value="Tamil Nadu">Tamil Nadu ({categoryMeta.total_tamil_nadu || 74})</option>
              <option value="all">All Registered States ({categoryMeta.total_all || 76})</option>
            </select>

            <select
              aria-label="Filter by District"
              value={districtFilter}
              onChange={(e) => setDistrictFilter(e.target.value)}
              className="border border-[var(--border-primary)] bg-[var(--surface-paper)] px-3 py-2 font-ui text-xs text-[var(--text-primary)]"
            >
              <option value="all">{t.giAllDistricts}</option>
              {districtsCombined.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by Verification Status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value as "all" | "registered" | "pending")}
              className="border border-[var(--border-primary)] bg-[var(--surface-paper)] px-3 py-2 font-ui text-xs text-[var(--text-primary)]"
            >
              <option value="all">{t.giStatusAll}</option>
              <option value="registered">{t.giStatusRegistered}</option>
              <option value="pending">{t.giStatusPending}</option>
            </select>

            <select
              aria-label="Filter by Registration Year"
              value={yearFilter}
              onChange={(e) => setYearFilter(e.target.value)}
              className="border border-[var(--border-primary)] bg-[var(--surface-paper)] px-3 py-2 font-ui text-xs text-[var(--text-primary)]"
            >
              <option value="all">{t.giAllYears}</option>
              {YEARS_LIST.map((yr) => (
                <option key={yr} value={yr}>
                  Year {yr}
                </option>
              ))}
            </select>

            <BrassButton type="button" variant="walnut" onClick={resetAllFilters}>
              {t.giResetBtn}
            </BrassButton>
          </div>
        </div>
      </ParchmentCard>

      {/* Rich Individual GI Discovery Profile */}
      <div ref={profileSectionRef}>
        {loadingProfile && <ArchiveStateBanner kind="loading" message={t.loadingText} />}
        {!loadingProfile && selectedProfile && (
          <ParchmentCard accent={selectedProfile.is_registered ? "forest" : "terracotta"} className="p-6 md:p-8">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-[var(--border-subtle)] pb-4">
              <div className="flex flex-wrap items-center gap-2">
                <WaxSealBadge
                  label={
                    selectedProfile.is_registered
                      ? `Registered GI · App #${selectedProfile.registration.application_number}`
                      : `${selectedProfile.registration.registration_status} · App #${selectedProfile.registration.application_number}`
                  }
                  tone={statusTone(selectedProfile.is_registered, selectedProfile.registration.registration_status)}
                  showEmblem
                />
                <WaxSealBadge label={catLabel(selectedProfile.category)} tone="burgundy" />
                <WaxSealBadge label={`${selectedProfile.district}, ${selectedProfile.state}`} tone="bronze" />
              </div>
              <button
                type="button"
                onClick={() => setSelectedProfile(null)}
                className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] px-3 py-1 font-ui text-xs font-semibold text-[var(--text-primary)] hover:border-[var(--accent-burgundy)]"
              >
                × Close Dossier
              </button>
            </div>

            {!selectedProfile.is_registered && (
              <div className="mb-5 border-2 border-[#B28A45] bg-[#B28A45]/15 px-4 py-3 font-ui text-xs font-semibold text-[var(--text-primary)]">
                ⚠ {t.giPendingWarning} ({selectedProfile.verification_status})
              </div>
            )}

            {/* Profile Hero Grid */}
            <div className="grid gap-6 lg:grid-cols-[1.05fr_1.45fr]">
              <div className="space-y-4">
                <AttributedImage
                  imageUrl={selectedProfile.primary_image?.image_url}
                  sourcePageUrl={selectedProfile.primary_image?.source_page_url}
                  creator={selectedProfile.primary_image?.creator}
                  license={selectedProfile.primary_image?.license}
                  caption={selectedProfile.primary_image?.caption || selectedProfile.name}
                  provider={selectedProfile.primary_image?.provider || "Wikimedia Commons"}
                  alt={selectedProfile.name}
                />

                {/* Photo Gallery Strip */}
                {(selectedProfile.image_gallery || []).length > 1 && (
                  <div>
                    <h3 className="mb-2 font-ui text-[11px] font-bold uppercase tracking-wider text-[var(--text-muted)]">
                      Verified Visual Specimens
                    </h3>
                    <div className="grid grid-cols-2 gap-2.5">
                      {selectedProfile.image_gallery!.slice(0, 4).map((gal, idx) => (
                        <AttributedImage
                          key={idx}
                          imageUrl={gal.image_url}
                          sourcePageUrl={gal.source_page_url}
                          creator={gal.creator}
                          license={gal.license}
                          caption={gal.caption}
                          provider={gal.provider || "Wikimedia Commons"}
                          alt={`${selectedProfile.name} view ${idx + 1}`}
                        />
                      ))}
                    </div>
                  </div>
                )}
              </div>

              <div className="space-y-5">
                <div>
                  <h2 className="font-display text-3xl font-bold text-[var(--text-primary)]">
                    {selectedProfile.display_name || selectedProfile.name}
                  </h2>
                  {selectedProfile.display_name !== selectedProfile.official_name && (
                    <p className="mt-0.5 font-ui text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      Official IP India Registry Name: {selectedProfile.official_name}
                    </p>
                  )}
                  {selectedProfile.tamil_name && (
                    <p className="mt-1 font-serif text-lg font-medium text-[var(--accent-terracotta)]">
                      {selectedProfile.tamil_name}
                    </p>
                  )}
                  <p className="mt-3 font-serif text-base leading-relaxed text-[var(--text-secondary)]">
                    {selectedProfile.detailed_description || selectedProfile.description}
                  </p>
                  {selectedProfile.alternate_names?.length > 0 && (
                    <div className="mt-3 flex flex-wrap items-center gap-1.5">
                      <span className="font-ui text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                        Also Known As:
                      </span>
                      {selectedProfile.alternate_names.map((alt) => (
                        <span
                          key={alt}
                          className="border border-[var(--border-subtle)] bg-[var(--surface-elevated)] px-2 py-0.5 font-ui text-[11px] text-[var(--text-secondary)]"
                        >
                          {alt}
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                {/* Story Accordion */}
                <div className="border border-[var(--border-primary)] bg-[var(--surface-elevated)]">
                  {[
                    {
                      key: "origin",
                      title: t.giStoryOrigin,
                      body: selectedProfile.historical_evolution || selectedProfile.description,
                    },
                    {
                      key: "process",
                      title: t.giStoryProcess,
                      body: selectedProfile.traditional_method,
                    },
                    {
                      key: "geo",
                      title: t.giStoryGeography,
                      body: `${selectedProfile.geographical_characteristics} Origin Belt: ${selectedProfile.geographical_area}.`,
                    },
                    {
                      key: "communities",
                      title: t.giStoryCommunities,
                      body: selectedProfile.communities_involved,
                      chips: selectedProfile.materials,
                    },
                    {
                      key: "challenges",
                      title: t.giStoryPreservation,
                      body: selectedProfile.current_challenges,
                    },
                  ].map((sec) => {
                    const isOpen = openStoryTab === sec.key;
                    return (
                      <div key={sec.key} className="border-b border-[var(--border-subtle)] last:border-b-0">
                        <button
                          type="button"
                          onClick={() => setOpenStoryTab(isOpen ? "" : sec.key)}
                          className="flex w-full items-center justify-between px-4 py-3 text-left font-display text-sm font-bold text-[var(--text-primary)] hover:bg-[var(--surface-paper)]"
                        >
                          <span>{sec.title}</span>
                          <span className="font-ui text-xs text-[var(--accent-burgundy)]">
                            {isOpen ? "−" : "+"}
                          </span>
                        </button>
                        {isOpen && (
                          <div className="border-t border-[var(--border-subtle)] bg-[var(--surface-paper)] px-4 py-3 font-serif text-sm leading-relaxed text-[var(--text-secondary)]">
                            <p>{sec.body}</p>
                            {sec.chips && sec.chips.length > 0 && (
                              <div className="mt-2.5 flex flex-wrap gap-1.5">
                                {sec.chips.map((mat) => (
                                  <span
                                    key={mat}
                                    className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] px-2.5 py-0.5 font-ui text-[11px] font-semibold text-[var(--text-primary)]"
                                  >
                                    {mat}
                                  </span>
                                ))}
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>

                {/* Official IP India Registry Dossier Card */}
                <div className="border-2 border-[var(--border-primary)] bg-[var(--surface-paper)] p-4">
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                    <h3 className="font-display text-sm font-bold uppercase tracking-wider text-[var(--accent-burgundy)]">
                      {t.giOfficialRegCard}
                    </h3>
                    <a
                      href={selectedProfile.registration.official_reference_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="font-ui text-xs font-semibold text-[var(--accent-forest)] underline"
                    >
                      Verify on IP India Portal ↗
                    </a>
                  </div>
                  <div className="grid gap-2 text-xs sm:grid-cols-2">
                    <div>
                      <span className="font-ui font-semibold text-[var(--text-muted)]">Application No.: </span>
                      <span className="font-bold text-[var(--text-primary)]">
                        #{selectedProfile.registration.application_number || "N/A"}
                      </span>
                    </div>
                    <div>
                      <span className="font-ui font-semibold text-[var(--text-muted)]">Verified Status: </span>
                      <span
                        className={`font-bold ${
                          selectedProfile.is_registered ? "text-[var(--accent-forest)]" : "text-[#9A5B13]"
                        }`}
                      >
                        {selectedProfile.registration.registration_status}
                      </span>
                    </div>
                    <div>
                      <span className="font-ui font-semibold text-[var(--text-muted)]">Filing Date: </span>
                      <span className="text-[var(--text-primary)]">
                        {selectedProfile.registration.filing_date || "Official Register Filing"}
                      </span>
                    </div>
                    <div>
                      <span className="font-ui font-semibold text-[var(--text-muted)]">Registration Date: </span>
                      <span className="text-[var(--text-primary)]">
                        {selectedProfile.is_registered
                          ? selectedProfile.registration.registration_date || "Registered"
                          : "Not yet granted (Pending / Review)"}
                      </span>
                    </div>
                    <div className="sm:col-span-2">
                      <span className="font-ui font-semibold text-[var(--text-muted)]">Registered Applicant: </span>
                      <span className="text-[var(--text-primary)]">
                        {selectedProfile.registration.applicant_name || "Authorized Guild / Producer Society"}
                      </span>
                    </div>
                    <div className="sm:col-span-2">
                      <span className="font-ui font-semibold text-[var(--text-muted)]">Production Area: </span>
                      <span className="text-[var(--text-primary)]">{selectedProfile.geographical_area}</span>
                    </div>
                    {selectedProfile.secondary_sources && selectedProfile.secondary_sources.length > 0 && (
                      <div className="sm:col-span-2 flex flex-wrap gap-1.5 pt-1">
                        {selectedProfile.secondary_sources.map((src) => (
                          <span
                            key={src}
                            className="border border-[var(--border-subtle)] bg-[var(--surface-elevated)] px-2 py-0.5 font-ui text-[10px] font-medium text-[var(--text-muted)]"
                          >
                            Source: {src}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>

                  <div className="mt-4 flex flex-wrap gap-2">
                    <BrassButton
                      type="button"
                      variant="primary"
                      onClick={() => {
                        if (selectedProfile.latitude && selectedProfile.longitude) {
                          setMapCenter([selectedProfile.longitude, selectedProfile.latitude]);
                          setMapZoom(10.0);
                        }
                        if (selectedProfile.district) {
                          openDistrict(
                            selectedProfile.district,
                            selectedProfile.latitude ?? undefined,
                            selectedProfile.longitude ?? undefined
                          );
                        }
                        mapSectionRef.current?.scrollIntoView({ behavior: "smooth" });
                      }}
                    >
                      Plot Origin Belt on Map
                    </BrassButton>
                    {selectedProfile.latitude && selectedProfile.longitude && (
                      <BrassButton
                        href={`/travel?dest_lat=${selectedProfile.latitude}&dest_lng=${selectedProfile.longitude}&dest_label=${encodeURIComponent(selectedProfile.name)}`}
                        variant="secondary"
                      >
                        Plan Travel Here →
                      </BrassButton>
                    )}
                    <BrassButton
                      href={`/atlas?q=${encodeURIComponent(selectedProfile.district)}`}
                      variant="walnut"
                    >
                      Explore {selectedProfile.district} Atlas
                    </BrassButton>
                  </div>
                </div>
              </div>
            </div>

            {/* "While You're Here, Fellow Explorer..." Cross-Links */}
            {selectedProfile.while_you_are_here && (
              <div className="mt-6 border-t-2 border-[var(--border-primary)] pt-5">
                <h3 className="font-display text-xl font-bold text-[var(--accent-burgundy)]">
                  {t.giWhileHereTitle}
                </h3>
                <p className="mt-1 font-serif text-sm text-[var(--text-secondary)]">
                  Nearby cultural monuments, traditional dishes, neighbouring GI treasures, and living workshops around{" "}
                  <strong>{selectedProfile.district}</strong>:
                </p>

                <div className="mt-4 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
                  {/* Heritage Monuments */}
                  <div className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] p-3.5">
                    <h4 className="font-ui text-xs font-bold uppercase tracking-wider text-[var(--accent-burgundy)]">
                      Heritage Monuments &amp; Places
                    </h4>
                    <ul className="mt-2 space-y-2 text-xs">
                      {(selectedProfile.while_you_are_here.heritage_places || []).length === 0 ? (
                        <li className="text-[var(--text-muted)]">
                          Explore <Link href={`/atlas?q=${encodeURIComponent(selectedProfile.district)}`} className="underline">Cultural Atlas</Link> for regional sites.
                        </li>
                      ) : (
                        selectedProfile.while_you_are_here.heritage_places.map((hp: any) => (
                          <li key={hp.id} className="border-b border-[var(--border-subtle)] pb-1.5 last:border-b-0">
                            <Link
                              href={`/atlas?q=${encodeURIComponent(hp.name)}`}
                              className="font-semibold text-[var(--text-primary)] hover:underline"
                            >
                              {hp.name}
                            </Link>
                            <div className="text-[11px] text-[var(--text-muted)]">
                              {hp.category} {hp.distance_km != null ? `· ${hp.distance_km} km away` : ""}
                            </div>
                          </li>
                        ))
                      )}
                    </ul>
                  </div>

                  {/* Traditional Regional Foods */}
                  <div className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] p-3.5">
                    <h4 className="font-ui text-xs font-bold uppercase tracking-wider text-[var(--accent-terracotta)]">
                      Traditional Local Dishes
                    </h4>
                    <ul className="mt-2 space-y-2 text-xs">
                      {(selectedProfile.while_you_are_here.traditional_foods || []).length === 0 ? (
                        <li className="text-[var(--text-muted)]">Discover regional Tamil cuisine in the Heritage Voyage hub.</li>
                      ) : (
                        selectedProfile.while_you_are_here.traditional_foods.map((fd: any) => (
                          <li key={fd.id} className="border-b border-[var(--border-subtle)] pb-1.5 last:border-b-0">
                            <div className="font-semibold text-[var(--text-primary)]">{fd.name}</div>
                            <div className="line-clamp-2 text-[11px] text-[var(--text-muted)]">{fd.short_description}</div>
                          </li>
                        ))
                      )}
                    </ul>
                  </div>

                  {/* Neighbouring GI Treasures */}
                  <div className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] p-3.5">
                    <h4 className="font-ui text-xs font-bold uppercase tracking-wider text-[var(--accent-forest)]">
                      Nearby GI Treasures
                    </h4>
                    <ul className="mt-2 space-y-2 text-xs">
                      {(selectedProfile.while_you_are_here.other_gi_products || []).slice(0, 4).map((og: any) => (
                        <li key={og.id} className="border-b border-[var(--border-subtle)] pb-1.5 last:border-b-0">
                          <button
                            type="button"
                            onClick={() => openProfile(og.slug)}
                            className="text-left font-semibold text-[var(--accent-forest)] hover:underline"
                          >
                            {og.display_name || og.name}
                          </button>
                          <div className="text-[11px] text-[var(--text-muted)]">
                            {og.district} · App #{og.application_number}{" "}
                            {og.distance_km != null ? `(${og.distance_km} km)` : ""}
                          </div>
                        </li>
                      ))}
                    </ul>
                  </div>

                  {/* Living Workshops & Stays */}
                  <div className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] p-3.5">
                    <h4 className="font-ui text-xs font-bold uppercase tracking-wider text-[var(--text-primary)]">
                      Workshops &amp; Nearby Stays
                    </h4>
                    <ul className="mt-2 space-y-2 text-xs">
                      {(selectedProfile.while_you_are_here.artisan_skills || []).map((sk: any) => (
                        <li key={sk.id} className="border-b border-[var(--border-subtle)] pb-1.5">
                          <Link href="/hall" className="font-semibold text-[var(--accent-burgundy)] hover:underline">
                            {sk.name}
                          </Link>
                          <div className="text-[11px] text-[var(--text-muted)]">{sk.region} · SkillFossil</div>
                        </li>
                      ))}
                      {(selectedProfile.while_you_are_here.nearby_stays || []).slice(0, 2).map((st: any, idx: number) => (
                        <li key={idx} className="border-b border-[var(--border-subtle)] pb-1.5 last:border-b-0">
                          <div className="font-semibold text-[var(--text-primary)]">{st.name}</div>
                          <div className="text-[11px] text-[var(--text-muted)]">
                            {st.stay_type} · {st.distance_km} km away
                          </div>
                        </li>
                      ))}
                      {(!selectedProfile.while_you_are_here.artisan_skills?.length &&
                        !selectedProfile.while_you_are_here.nearby_stays?.length) && (
                        <li className="text-[var(--text-muted)]">
                          Open <Link href="/travel" className="underline">Journeys &amp; Stays</Link> to fetch live accommodations nearby.
                        </li>
                      )}
                    </ul>
                  </div>
                </div>
              </div>
            )}
          </ParchmentCard>
        )}
      </div>

      {/* Interactive Tamil Nadu 38-District & GI Atlas */}
      <div ref={mapSectionRef}>
        <ParchmentCard accent="gold" className="p-5 md:p-6">
          <div className="mb-3 flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex items-center gap-2">
                <BrassCompassIcon size={22} />
                <h2 className="font-display text-2xl font-bold text-[var(--text-primary)]">
                  {t.giDistrictMapTitle}
                </h2>
              </div>
              <p className="mt-1 font-serif text-sm text-[var(--text-secondary)]">
                {t.giDistrictMapHint}
              </p>
            </div>
            <div className="flex items-center gap-3 font-ui text-[11px]">
              <span className="inline-flex items-center gap-1.5">
                <span className="h-3 w-3 rounded-full border border-[#2B5B45] bg-[#2B5B45]" />
                Registered GI Pin
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-3 w-3 rounded-full border border-[#80603A] bg-[#D49F4A]" />
                Pending / Review Pin
              </span>
              <button
                type="button"
                onClick={() => {
                  setSelectedDistrict("");
                  setDistrictDossier(null);
                  setMapCenter([78.65, 10.95]);
                  setMapZoom(6.4);
                }}
                className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] px-2.5 py-1 font-semibold hover:border-[var(--accent-burgundy)]"
              >
                Reset Map View
              </button>
            </div>
          </div>

          {/* Quick District Selection Chips */}
          <div className="mb-3 flex flex-wrap gap-1.5">
            {FEATURED_DISTRICTS.map((dt) => (
              <button
                key={dt}
                type="button"
                onClick={() => openDistrict(dt)}
                className={`border px-2.5 py-1 font-ui text-[11px] font-semibold transition-colors ${
                  selectedDistrict === dt
                    ? "border-[var(--accent-burgundy)] bg-[var(--accent-burgundy)] text-[#F8EFDA]"
                    : "border-[var(--border-subtle)] bg-[var(--surface-elevated)] text-[var(--text-secondary)] hover:border-[var(--accent-burgundy)]"
                }`}
              >
                {dt}
              </button>
            ))}
          </div>

          <div className="grid gap-5 lg:grid-cols-[1.4fr_1fr]">
            <MapLibreAtlas
              center={mapCenter}
              zoom={mapZoom}
              heightClass="h-[490px]"
              markers={mapMarkers}
              geoJsonUrl="/data/tn_districts.geojson"
              selectedDistrict={selectedDistrict}
              highlightGeoJson={selectedProfile?.boundary_geojson}
              onSelectMarker={(mk) => openProfile(mk.id)}
              onSelectDistrict={(dt, cLat, cLng) => openDistrict(dt, cLat, cLng)}
            />

            {/* District Discovery Panel */}
            <div className="flex max-h-[490px] flex-col overflow-y-auto border-2 border-[var(--border-primary)] bg-[var(--surface-paper)] p-4">
              {loadingDistrict ? (
                <ArchiveStateBanner kind="loading" message="Opening district dossier..." />
              ) : !districtDossier ? (
                <div className="flex h-full flex-col items-center justify-center p-4 text-center">
                  <BrassCompassIcon size={40} />
                  <h3 className="mt-3 font-display text-lg font-bold text-[var(--text-primary)]">
                    District Intelligence Explorer
                  </h3>
                  <p className="mt-1.5 font-serif text-sm text-[var(--text-secondary)]">
                    {t.giClickDistrictPrompt}
                  </p>
                  <p className="mt-2 font-ui text-xs text-[var(--text-muted)]">
                    Covers all 38 districts of Tamil Nadu from Kanniyakumari to Thiruvallur.
                  </p>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="border-b border-[var(--border-subtle)] pb-3">
                    <div className="flex items-center justify-between gap-2">
                      <h3 className="font-display text-xl font-bold text-[var(--accent-burgundy)]">
                        {districtDossier.district} District
                      </h3>
                      <WaxSealBadge label={`${districtDossier.gi_count} GI Treasures`} tone="forest" />
                    </div>
                    <p className="mt-1 font-ui text-xs text-[var(--text-muted)]">
                      Click any treasure below to view full heritage history, imagery &amp; IP India record.
                    </p>
                  </div>

                  {/* Direct GI Products in District */}
                  {districtDossier.gi_products.length > 0 ? (
                    <div className="space-y-2">
                      <h4 className="font-ui text-[11px] font-bold uppercase tracking-wider text-[var(--text-muted)]">
                        GI Products Originating in {districtDossier.district}
                      </h4>
                      {districtDossier.gi_products.map((gp) => (
                        <button
                          key={gp.id}
                          type="button"
                          onClick={() => openProfile(gp.slug)}
                          className="flex w-full items-center gap-2.5 border border-[var(--border-subtle)] bg-[var(--surface-elevated)] p-2 text-left transition-colors hover:border-[var(--accent-burgundy)]"
                        >
                          <GIThumbnail
                            src={gp.primary_image?.image_url}
                            alt={gp.name}
                            iconSize={20}
                            className="h-10 w-12 shrink-0 border border-[var(--border-subtle)] object-cover"
                          />
                          <div className="min-w-0 flex-1">
                            <div className="truncate font-display text-sm font-bold text-[var(--text-primary)]">
                              {gp.display_name || gp.name}
                            </div>
                            <div className="flex flex-wrap items-center gap-1.5 font-ui text-[11px] text-[var(--text-muted)]">
                              <span>{catLabel(gp.category)}</span>
                              <span>· App #{gp.registration.application_number}</span>
                            </div>
                          </div>
                          <span
                            className={`shrink-0 px-1.5 py-0.5 font-ui text-[10px] font-bold uppercase ${
                              gp.is_registered
                                ? "bg-[var(--accent-forest)]/15 text-[var(--accent-forest)]"
                                : "bg-[#B28A45]/25 text-[#8B4B34]"
                            }`}
                          >
                            {gp.is_registered ? "GI ✓" : "Pending"}
                          </span>
                        </button>
                      ))}
                    </div>
                  ) : (
                    <div className="space-y-2">
                      <div className="border border-[var(--border-subtle)] bg-[var(--surface-elevated)] p-2.5 font-ui text-xs text-[var(--text-secondary)]">
                        No dedicated single-district GI registered yet inside {districtDossier.district} — explore adjacent regional belt GIs within 85 km below:
                      </div>
                      {districtDossier.nearby_gi_products.map((ng) => (
                        <button
                          key={ng.id}
                          type="button"
                          onClick={() => openProfile(ng.slug)}
                          className="flex w-full items-center justify-between gap-2 border border-[var(--border-subtle)] bg-[var(--surface-elevated)] p-2 text-left hover:border-[var(--accent-burgundy)]"
                        >
                          <div>
                            <div className="font-display text-sm font-bold text-[var(--text-primary)]">{ng.name}</div>
                            <div className="font-ui text-[11px] text-[var(--text-muted)]">
                              {ng.district} · {ng.distance_km} km away
                            </div>
                          </div>
                          <span className="font-ui text-[11px] font-semibold text-[var(--accent-burgundy)]">Open →</span>
                        </button>
                      ))}
                    </div>
                  )}

                  {/* Special Heritage Attractions & Traditional Foods */}
                  {(districtDossier.heritage_places.length > 0 || districtDossier.regional_foods.length > 0) && (
                    <div className="space-y-2 border-t border-[var(--border-subtle)] pt-3">
                      <h4 className="font-ui text-[11px] font-bold uppercase tracking-wider text-[var(--accent-burgundy)]">
                        What&apos;s Special in {districtDossier.district}
                      </h4>
                      {districtDossier.heritage_places.slice(0, 3).map((hp: any) => (
                        <Link
                          key={hp.id}
                          href={`/atlas?q=${encodeURIComponent(hp.name)}`}
                          className="block border border-[var(--border-subtle)] bg-[var(--surface-elevated)] p-2 hover:border-[var(--accent-burgundy)]"
                        >
                          <div className="font-display text-xs font-bold text-[var(--text-primary)]">
                            🏛 {hp.name}
                          </div>
                          <div className="line-clamp-1 font-ui text-[11px] text-[var(--text-muted)]">
                            {hp.category} {hp.distance_km != null ? `· ${hp.distance_km} km` : ""}
                          </div>
                        </Link>
                      ))}
                      {districtDossier.regional_foods.slice(0, 3).map((rf: any) => (
                        <div
                          key={rf.id}
                          className="border border-[var(--border-subtle)] bg-[var(--surface-elevated)] p-2"
                        >
                          <div className="font-display text-xs font-bold text-[var(--text-primary)]">
                            🍲 {rf.name}
                          </div>
                          <div className="line-clamp-1 font-ui text-[11px] text-[var(--text-muted)]">
                            {rf.dish_category} · {rf.district}
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </ParchmentCard>
      </div>

      <OrnamentalDivider label={`GI Collection Explorer · Showing ${products.length} of ${totalProducts}`} />

      {/* Progressive GI Catalogue Grid */}
      {loading && <ArchiveStateBanner kind="loading" message={t.loadingText} />}
      {error && <ArchiveStateBanner kind="error" message={error} onRetry={() => loadCatalogue(0, false)} />}

      {!loading && products.length === 0 && (
        <ArchiveStateBanner
          kind="empty"
          message="No Geographical Indications match your current filters. Try clearing filters or searching another term."
          onRetry={resetAllFilters}
        />
      )}

      <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
        {products.map((g) => (
          <ParchmentCard
            key={g.id}
            accent={g.is_registered ? "gold" : "terracotta"}
            className="flex flex-col justify-between p-4"
          >
            <div>
              {/* Specimen Photo */}
              <div className="mb-3 overflow-hidden border border-[var(--border-primary)] bg-[var(--surface-elevated)]">
                <GIThumbnail
                  src={g.primary_image?.image_url}
                  alt={g.name}
                  iconSize={40}
                  className="h-44 w-full object-cover transition-transform duration-300 hover:scale-105"
                />
              </div>

              <div className="mb-2 flex flex-wrap items-center justify-between gap-1.5">
                <WaxSealBadge
                  label={g.is_registered ? "Registered GI" : g.registration.registration_status}
                  tone={statusTone(g.is_registered, g.registration.registration_status)}
                />
                <span className="font-ui text-[11px] font-bold text-[var(--text-muted)]">
                  App #{g.registration.application_number || "GI"}
                </span>
              </div>

              <h3 className="font-display text-lg font-bold text-[var(--text-primary)]">
                {g.display_name || g.name}
              </h3>
              {g.tamil_name && (
                <p className="font-serif text-xs font-medium text-[var(--accent-terracotta)]">{g.tamil_name}</p>
              )}
              <p className="mt-1 font-ui text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                {g.district ? `${g.district}, ` : ""}
                {g.state} · {catLabel(g.category)}
              </p>
              <p className="mt-2 line-clamp-2 font-serif text-sm text-[var(--text-secondary)]">
                {g.description}
              </p>
            </div>

            <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--border-subtle)] pt-3">
              <span className="font-ui text-[11px] text-[var(--text-muted)]">
                {g.is_registered
                  ? `Reg: ${g.registration.registration_date || "Registered"}`
                  : `Filed: ${g.registration.filing_date || "Pending"}`}
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => openProfile(g.slug)}
                  className="border border-[var(--accent-burgundy)] bg-[var(--accent-burgundy)] px-3 py-1 font-ui text-xs font-semibold text-[#F8EFDA] transition-opacity hover:opacity-90"
                >
                  {t.giInspectBtn}
                </button>
              </div>
            </div>
          </ParchmentCard>
        ))}
      </div>

      {/* Real Progressive Pagination */}
      {hasMore && nextOffset !== null && (
        <div className="flex justify-center pt-2">
          <BrassButton
            type="button"
            variant="primary"
            disabled={loadingMore}
            onClick={() => loadCatalogue(nextOffset, true)}
          >
            {loadingMore
              ? t.loadingText
              : `${t.giDiscoverMore} (${products.length} / ${totalProducts})`}
          </BrassButton>
        </div>
      )}
    </div>
  );
}

export default function GIExplorerPage() {
  return (
    <Suspense fallback={<ArchiveStateBanner kind="loading" message="Loading GI Heritage Intelligence..." />}>
      <GIExplorerContent />
    </Suspense>
  );
}
