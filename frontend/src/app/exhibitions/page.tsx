"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArchiveStateBanner, BrassButton, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { MuseumArtifactIcon } from "@/components/heritage/EngravedIcons";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function CuratedExhibitionsPage() {
  const { t } = useArchive();
  const [exhibitions, setExhibitions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<{ items: any[] }>("/collections?exhibitions_only=true&public_only=true", { skipAuth: true })
      .then((res) => setExhibitions(res.items || []))
      .catch((e) => setError(e.message || "Could not load curated exhibitions."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border-subtle)] pb-6">
        <div className="flex items-center gap-4">
          <MuseumArtifactIcon size={44} />
          <div>
            <WaxSealBadge label={t.navCompendium} tone="burgundy" showEmblem />
            <h1 className="font-display text-4xl font-bold mt-1">{t.linkExhibitions}</h1>
          </div>
        </div>
        <BrassButton href="/my-collections" variant="secondary">{t.linkMyCollections}</BrassButton>
      </div>

      {loading && <ArchiveStateBanner kind="loading" message={t.loadingText} />}
      {error && <ArchiveStateBanner kind="error" message={error} />}

      <OrnamentalDivider label={t.secFeaturedExhibitions} />
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {exhibitions.map((ex) => (
          <ParchmentCard key={ex.id} accent="burgundy" className="space-y-3">
            <div className="flex flex-wrap justify-between gap-2">
              <WaxSealBadge label={t.linkExhibitions} tone="burgundy" showEmblem />
              <WaxSealBadge label={ex.visibility} tone="forest" />
            </div>
            <h2 className="font-display text-3xl font-bold">{ex.title}</h2>
            {ex.curator_name && <p className="font-annotation text-xs italic text-[var(--text-accent)]">{ex.curator_name}</p>}
            <p className="font-body text-sm">{ex.description}</p>
            <div className="space-y-1.5 pt-2">
              {(ex.items || []).map((it: any) => (
                <div key={it.id} className="border-l-2 border-[var(--accent-gold)] bg-[var(--surface-elevated)] px-3 py-1.5 text-xs">
                  <strong className="uppercase text-[var(--text-accent)]">{it.module.replace("_", " ")}</strong> · {it.title}
                  {it.curator_note && <span className="block font-annotation italic">{it.curator_note}</span>}
                </div>
              ))}
            </div>
            <div className="pt-2">
              <Link href="/atlas" className="font-heading text-xs uppercase text-[var(--text-accent)] underline">
                {t.linkAtlas} →
              </Link>
            </div>
          </ParchmentCard>
        ))}
      </div>
    </div>
  );
}
