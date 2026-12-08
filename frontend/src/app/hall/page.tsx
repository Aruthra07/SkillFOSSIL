"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArchiveStateBanner, BrassButton, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import {
  ArchivalLanternIcon,
  BrassCompassIcon,
  TempleArchitectureIcon,
  TraditionalLoomToolsIcon,
  VintageCameraIcon,
} from "@/components/heritage/EngravedIcons";
import { AntiqueLeafletMap } from "@/components/culture/AntiqueLeafletMap";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function DiscoveryHallPage() {
  const { user, t } = useArchive();
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [regionFilter, setRegionFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");

  const loadHall = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (regionFilter) params.set("region", regionFilter);
      if (categoryFilter) params.set("category", categoryFilter);
      const res = await apiFetch<any>(`/discovery/hall?${params.toString()}`);
      setData(res);
    } catch (e: any) {
      setError(e.message || "Could not load Discovery Hall.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHall();
  }, [regionFilter, categoryFilter]);

  const entrances = [
    { href: "/culture", name: "CultureGraph", desc: "Relationships, map & traditions", icon: <BrassCompassIcon size={32} /> },
    { href: "/echo", name: "EchoArchive", desc: "Private memory vault", icon: <VintageCameraIcon size={32} /> },
    { href: "/memory-bridge", name: "MemoryBridge", desc: "Oral histories & keepers", icon: <ArchivalLanternIcon size={32} /> },
    { href: "/skills", name: "SkillFossil", desc: "Craft techniques & apprentices", icon: <TraditionalLoomToolsIcon size={32} /> },
    { href: "/heritage", name: "HeritageAR", desc: "3D monuments & trails", icon: <TempleArchitectureIcon size={32} /> },
  ];

  const mapMarkers = (data?.heritage_locations || []).map((loc: any) => ({
    id: loc.id,
    title: loc.name,
    subtitle: `${loc.site_type} · ${loc.historical_period}`,
    latitude: loc.latitude,
    longitude: loc.longitude,
  }));

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 space-y-10">
      {/* Illustrated Discovery Hero */}
      <div className="cartography-surface border border-[#80603A] p-8 engraved-border">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <WaxSealBadge label={user ? `Welcome, ${user.profile.display_name}` : "Explorer Hall"} tone="burgundy" showEmblem />
            <h1 className="font-display text-4xl font-bold mt-2">{t.linkHall}</h1>
            <p className="font-body text-sm text-[var(--text-secondary)] mt-1 max-w-2xl">
              {t.supportingStatement}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <BrassButton href="/search" variant="primary">{t.linkSearch}</BrassButton>
            <BrassButton href="/contribute" variant="secondary">{t.secContribute}</BrassButton>
          </div>
        </div>

        <div className="mt-6 grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          {entrances.map((ent) => (
            <Link
              key={ent.href}
              href={ent.href}
              className="parchment-grain border border-[#80603A] p-4 hover:border-[#713C37] transition-colors flex flex-col gap-2"
            >
              {ent.icon}
              <div className="font-heading text-xs font-bold uppercase tracking-[0.14em] text-[#211811]">{ent.name}</div>
              <div className="font-body text-xs text-[#392419]">{ent.desc}</div>
            </Link>
          ))}
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3">
        <input
          value={regionFilter}
          onChange={(e) => setRegionFilter(e.target.value)}
          placeholder="Filter region..."
          className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-xs"
        />
        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-xs"
        >
          <option value="">All Categories</option>
          <option value="Handloom and textiles">Handloom and textiles</option>
          <option value="Traditional crafts">Traditional crafts</option>
          <option value="Folk arts">Folk arts</option>
        </select>
      </div>

      {loading && <ArchiveStateBanner kind="loading" message="Curating personalized archive recommendations..." />}
      {error && <ArchiveStateBanner kind="error" message={error} onRetry={loadHall} />}

      {data && (
        <>
          <OrnamentalDivider label="Recommended For Your Study" />
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {(data.recommendations || []).map((rec: any) => (
              <ParchmentCard key={rec.id} accent="gold" className="space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <WaxSealBadge label={rec.module} tone="bronze" />
                  <WaxSealBadge label={rec.verification_status} tone="forest" />
                </div>
                <h2 className="font-display text-2xl font-bold">{rec.title}</h2>
                <p className="font-sans text-xs text-[#713C37]">{rec.subtitle}</p>
                <p className="font-annotation text-xs italic text-[#392419] border-l-2 border-[#B28A45] pl-2">
                  Why recommended: {rec.reason}
                </p>
                <Link href={rec.href} className="inline-block pt-1 font-heading text-xs uppercase text-[#713C37] underline">
                  Open Folio →
                </Link>
              </ParchmentCard>
            ))}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
            <div className="lg:col-span-7 space-y-3">
              <OrnamentalDivider label="Interactive Heritage Map" />
              <AntiqueLeafletMap markers={mapMarkers} heightClass="h-[340px]" />
            </div>
            <div className="lg:col-span-5 space-y-4">
              <OrnamentalDivider label="Personal Ledger" />
              <ParchmentCard accent="burgundy" className="space-y-3">
                <h3 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">My Collections</h3>
                {data.my_collections?.length ? (
                  <ul className="space-y-2 text-xs">
                    {data.my_collections.map((c: any) => (
                      <li key={c.id} className="flex justify-between border-b border-[#80603A]/30 pb-1">
                        <Link href="/collections" className="font-semibold hover:underline">{c.title}</Link>
                        <span className="text-[#898071] uppercase">{c.visibility}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="font-body text-xs text-[#392419]">No personal collections yet. Curate one in Collections.</p>
                )}

                <h3 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37] pt-3">Saved Discoveries</h3>
                {data.saved_discoveries?.length ? (
                  <ul className="space-y-1 text-xs">
                    {data.saved_discoveries.map((b: any) => (
                      <li key={b.id}>{b.title} <span className="text-[#898071]">({b.module})</span></li>
                    ))}
                  </ul>
                ) : (
                  <p className="font-body text-xs text-[#392419]">Bookmark any record while exploring to save it here.</p>
                )}
              </ParchmentCard>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
