"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArchiveStateBanner, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { SailingShipIcon } from "@/components/heritage/EngravedIcons";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function SavedExpeditionsPage() {
  const { user, t } = useArchive();
  const [savedPlaces, setSavedPlaces] = useState<any[]>([]);
  const [itineraries, setItineraries] = useState<any[]>([]);
  const [savedStories, setSavedStories] = useState<any[]>([]);
  const [readingHistory, setReadingHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const loadAll = async () => {
    if (!user) {
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const [pl, it, st, rd] = await Promise.all([
        apiFetch<{ items: any[] }>("/atlas/saved"),
        apiFetch<{ items: any[] }>("/travel/itineraries"),
        apiFetch<{ items: any[] }>("/dispatch/saved-stories"),
        apiFetch<{ items: any[] }>("/reading/progress"),
      ]);
      setSavedPlaces(pl.items || []);
      setItineraries(it.items || []);
      setSavedStories(st.items || []);
      setReadingHistory(rd.items || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [user]);

  if (!user) {
    return (
      <div className="mx-auto max-w-4xl p-8">
        <ArchiveStateBanner kind="info" message={t.signInRequired} />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 space-y-8">
      <div className="flex items-center gap-4 border-b border-[var(--border-subtle)] pb-6">
        <SailingShipIcon size={44} />
        <div>
          <WaxSealBadge label={t.navPersonal} tone="burgundy" />
          <h1 className="font-display text-4xl font-bold mt-1">{t.linkExpeditions}</h1>
        </div>
      </div>

      {loading && <ArchiveStateBanner kind="loading" message={t.loadingText} />}

      <OrnamentalDivider label={`Saved Places (${savedPlaces.length})`} />
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {savedPlaces.map((sp) => (
          <ParchmentCard key={sp.saved_id} accent="gold" className="space-y-2">
            <h2 className="font-display text-2xl font-bold">{sp.place.name}</h2>
            <p className="font-sans text-xs text-[#713C37]">{sp.place.district}, {sp.place.state}</p>
            <div className="flex gap-3 text-xs font-heading uppercase">
              <Link href={`/atlas?place=${sp.place.slug}`} className="text-[#713C37] underline">Open on Atlas</Link>
              <button
                onClick={async () => { await apiFetch(`/atlas/saved/${sp.saved_id}`, { method: "DELETE" }); loadAll(); }}
                className="text-[#898071] hover:text-[#713C37]"
              >
                Remove
              </button>
            </div>
          </ParchmentCard>
        ))}
      </div>

      <OrnamentalDivider label={`Saved Travel Itineraries (${itineraries.length})`} />
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {itineraries.map((it) => (
          <ParchmentCard key={it.id} accent="burgundy" className="space-y-2">
            <div className="flex justify-between">
              <WaxSealBadge label={it.travel_mode} tone="bronze" />
              {it.distance_km && <span className="font-sans text-xs">{it.distance_km} km</span>}
            </div>
            <h2 className="font-display text-2xl font-bold">{it.title}</h2>
            <p className="font-sans text-xs text-[#392419]">{it.origin_label} → {it.destination_label}</p>
            <button
              onClick={async () => { await apiFetch(`/travel/itineraries/${it.id}`, { method: "DELETE" }); loadAll(); }}
              className="text-xs font-heading uppercase text-[#713C37] underline"
            >
              Delete Itinerary
            </button>
          </ParchmentCard>
        ))}
      </div>

      <OrnamentalDivider label={`Saved Stories & Reading Progress`} />
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {savedStories.map((st) => (
          <ParchmentCard key={st.id} accent="forest" className="space-y-1">
            <WaxSealBadge label={st.story_type} tone="forest" />
            <h3 className="font-display text-xl font-bold">{st.title}</h3>
            {st.source_url && <a href={st.source_url} target="_blank" rel="noreferrer" className="text-xs text-[#713C37] underline">Original Source ↗</a>}
          </ParchmentCard>
        ))}
        {readingHistory.map((rh) => (
          <ParchmentCard key={rh.id} className="space-y-1">
            <WaxSealBadge label={`Page ${rh.current_page} / ${rh.total_pages}`} tone="bronze" />
            <h3 className="font-display text-xl font-bold">{rh.title || rh.story_id}</h3>
          </ParchmentCard>
        ))}
      </div>
    </div>
  );
}
