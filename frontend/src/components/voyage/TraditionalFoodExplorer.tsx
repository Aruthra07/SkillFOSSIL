"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArchiveStateBanner, AttributedImage, BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

interface FoodItem {
  id: string;
  slug: string;
  name: string;
  local_name: string;
  district: string;
  state: string;
  region: string;
  cuisine_subregion: string;
  dish_category: string;
  short_description: string;
  ingredients: string[];
  speciality_note: string;
  festival_tradition: string;
  iconic_venues: { name: string; note: string }[];
  latitude?: number;
  longitude?: number;
  image?: any;
  source_url?: string;
}

export const TraditionalFoodExplorer: React.FC<{ initialSubregion?: string }> = ({ initialSubregion = "" }) => {
  const { lang, t } = useArchive();
  const [items, setItems] = useState<FoodItem[]>([]);
  const [subregions, setSubregions] = useState<string[]>([]);
  const [activeSubregion, setActiveSubregion] = useState(initialSubregion);
  const [query, setQuery] = useState("");
  const [total, setTotal] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [nextOffset, setNextOffset] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [slowWake, setSlowWake] = useState(false);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!loading) {
      setSlowWake(false);
      return;
    }
    const timer = setTimeout(() => setSlowWake(true), 4000);
    return () => clearTimeout(timer);
  }, [loading]);

  const loadFoods = useCallback(
    async (offset = 0, append = false, sub = activeSubregion, qText = query) => {
      if (append) setLoadingMore(true);
      else setLoading(true);
      setError(null);
      try {
        const sp = new URLSearchParams();
        sp.set("lang", lang);
        sp.set("limit", "6");
        sp.set("offset", String(offset));
        if (sub) sp.set("subregion", sub);
        if (qText.trim()) sp.set("q", qText.trim());
        const res = await apiFetch<{
          items: FoodItem[];
          total: number;
          has_more: boolean;
          next_offset: number | null;
          available_subregions: string[];
        }>(`/travel/foods?${sp.toString()}`, { skipAuth: true });

        setItems((prev) => (append ? [...prev, ...(res.items || [])] : res.items || []));
        setTotal(res.total || 0);
        setHasMore(Boolean(res.has_more));
        setNextOffset(res.next_offset);
        if (res.available_subregions?.length) {
          setSubregions(res.available_subregions);
        }
      } catch (e: any) {
        setError(e.message || "Could not load traditional food catalog.");
      } finally {
        setLoading(false);
        setLoadingMore(false);
      }
    },
    [lang, activeSubregion, query]
  );

  useEffect(() => {
    loadFoods(0, false, activeSubregion, query);
  }, [lang, activeSubregion]);

  return (
    <div className="space-y-4">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div>
          <WaxSealBadge label={t.voyageFoodTitle} tone="terracotta" showEmblem />
          <h2 className="font-display text-3xl font-bold mt-1">{t.voyageFoodTitle}</h2>
          <p className="font-sans text-xs text-[var(--text-muted)]">
            {loading && items.length === 0 ? t.loadingText : `${items.length} / ${total}`}
          </p>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            loadFoods(0, false, activeSubregion, query);
          }}
          className="flex gap-2"
        >
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t.foodSearchPlaceholder}
            aria-label={t.foodSearchPlaceholder}
            className="border border-[var(--input-border)] bg-[var(--input-bg)] px-3 py-1.5 text-xs min-w-[220px]"
          />
          <BrassButton type="submit" variant="secondary" className="py-1.5 px-3 text-[11px]">
            {t.navExplore}
          </BrassButton>
        </form>
      </div>

      {/* Subregion Filter Pills */}
      <div className="flex flex-wrap gap-1.5">
        <button
          type="button"
          onClick={() => setActiveSubregion("")}
          className={`border px-2.5 py-1 text-[11px] font-heading uppercase tracking-wider ${
            activeSubregion === ""
              ? "border-[var(--accent-gold)] bg-[var(--btn-primary-bg)] text-[var(--btn-primary-text)]"
              : "border-[var(--border-primary)] bg-[var(--surface-elevated)]"
          }`}
        >
          {t.foodAllSubregions}
        </button>
        {subregions.map((sr) => (
          <button
            key={sr}
            type="button"
            onClick={() => setActiveSubregion(sr)}
            className={`border px-2.5 py-1 text-[11px] font-heading uppercase tracking-wider ${
              activeSubregion === sr
                ? "border-[var(--accent-gold)] bg-[var(--btn-primary-bg)] text-[var(--btn-primary-text)]"
                : "border-[var(--border-primary)] bg-[var(--surface-elevated)]"
            }`}
          >
            {sr}
          </button>
        ))}
      </div>

      {loading && (
        <div className="space-y-2">
          <ArchiveStateBanner kind="loading" message={t.loadingText} />
          {slowWake && (
            <p className="font-annotation text-xs italic text-[var(--text-muted)]">
              {t.wakingBackendHint}
            </p>
          )}
        </div>
      )}
      {error && <ArchiveStateBanner kind="error" message={error} onRetry={() => loadFoods(0, false, activeSubregion, query)} />}

      {!loading && !error && items.length === 0 ? (
        <ArchiveStateBanner kind="empty" message="No traditional dishes matched this filter." />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {items.map((fd) => (
            <ParchmentCard key={fd.id} accent="terracotta" className="h-full flex flex-col justify-between space-y-3 p-4">
              <div className="space-y-2.5">
                <div className="flex justify-between items-center gap-2">
                  <WaxSealBadge label={fd.cuisine_subregion || fd.state} tone="bronze" />
                  <span className="font-sans text-[10px] uppercase text-[var(--text-accent)] font-semibold">{fd.dish_category}</span>
                </div>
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
                <div>
                  <h3 className="font-display text-xl font-bold text-[var(--text-heading)]">{fd.name}</h3>
                  <div className="font-annotation text-xs italic text-[var(--text-accent)]">
                    {fd.region}
                    {fd.local_name && fd.local_name !== fd.name ? ` · ${fd.local_name}` : ""}
                  </div>
                  <p className="mt-1.5 font-body text-xs text-[var(--text-secondary)] leading-relaxed">{fd.short_description}</p>
                </div>
              </div>

              <details className="border-t border-[var(--border-subtle)] pt-2 text-xs">
                <summary className="cursor-pointer font-heading uppercase text-[10px] tracking-wider text-[var(--text-accent)]">
                  {t.foodIngredients} · {t.foodVenues} +
                </summary>
                <div className="mt-2 space-y-2 text-[11px] text-[var(--text-primary)]">
                  {fd.ingredients?.length > 0 && (
                    <div>
                      <strong>{t.foodIngredients}:</strong> {fd.ingredients.join(", ")}
                    </div>
                  )}
                  {fd.speciality_note && (
                    <div>
                      <strong>{t.foodSpeciality}:</strong> {fd.speciality_note}
                    </div>
                  )}
                  {fd.festival_tradition && (
                    <div>
                      <strong>{t.foodFestival}:</strong> {fd.festival_tradition}
                    </div>
                  )}
                  {(fd.iconic_venues || []).length > 0 && (
                    <div>
                      <strong>{t.foodVenues}:</strong>{" "}
                      {fd.iconic_venues.map((v) => `${v.name} (${v.note})`).join("; ")}
                    </div>
                  )}
                  <div className="pt-1 flex justify-between items-center">
                    <Link
                      href={`/travel?dest=${encodeURIComponent(fd.district || fd.state)}${fd.latitude && fd.longitude ? `&lat=${fd.latitude}&lng=${fd.longitude}` : ""}`}
                      className="underline text-[var(--text-accent)] font-semibold uppercase font-heading text-[10px]"
                    >
                      {t.planFoodDetour} →
                    </Link>
                    {fd.source_url && (
                      <a href={fd.source_url} target="_blank" rel="noreferrer" className="underline text-[var(--text-muted)]">
                        {t.sourceRefLabel} ↗
                      </a>
                    )}
                  </div>
                </div>
              </details>
            </ParchmentCard>
          ))}
        </div>
      )}

      {hasMore && nextOffset !== null && (
        <div className="flex justify-center pt-2">
          <BrassButton
            type="button"
            variant="primary"
            disabled={loadingMore}
            onClick={() => loadFoods(nextOffset, true, activeSubregion, query)}
          >
            {loadingMore ? t.loadingText : t.foodLoadMore} ({total - items.length})
          </BrassButton>
        </div>
      )}
    </div>
  );
};
