"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArchiveStateBanner, AttributedImage, CitationPanel, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { TempleArchitectureIcon } from "@/components/heritage/EngravedIcons";
import { AntiqueLeafletMap } from "@/components/culture/AntiqueLeafletMap";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function HeritageARPage() {
  const { t } = useArchive();
  const [sites, setSites] = useState<any[]>([]);
  const [trails, setTrails] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiFetch<{ items: any[] }>("/heritage/sites", { skipAuth: true }),
      apiFetch<{ items: any[] }>("/heritage/trails", { skipAuth: true }),
    ])
      .then(([sRes, tRes]) => {
        setSites(sRes.items || []);
        setTrails(tRes.items || []);
      })
      .catch((e) => setError(e.message || "Unable to load HeritageAR sites."))
      .finally(() => setLoading(false));
  }, []);

  const markers = sites.map((s) => ({
    id: s.id,
    title: s.name,
    subtitle: `${s.site_type} · ${s.historical_period}`,
    latitude: s.latitude,
    longitude: s.longitude,
  }));

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#80603A]/50 pb-6">
        <div className="flex items-center gap-4">
          <TempleArchitectureIcon size={44} />
          <div>
            <WaxSealBadge label={`05 · ${t.prodHeritageAR}`} tone="bronze" />
            <h1 className="font-display text-4xl font-bold mt-1">{t.secHistoricalPlaces}</h1>
          </div>
        </div>
      </div>

      <ArchiveStateBanner
        kind="info"
        message="In-browser 3D architectural model studies (Three.js) and cartographic trails are active. Mobile camera AR (ARCore / Unity geospatial anchors) is represented as an honest integration boundary requiring a native mobile companion build."
      />

      {loading && <ArchiveStateBanner kind="loading" message="Unrolling expedition maps and architectural records..." />}
      {error && <ArchiveStateBanner kind="error" message={error} />}

      {!loading && (
        <>
          <AntiqueLeafletMap markers={markers} heightClass="h-[340px]" />

          <OrnamentalDivider label="Documented Monuments &amp; Cultural Landscapes" />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {sites.map((site) => (
              <ParchmentCard key={site.id} accent="burgundy" className="space-y-3">
                <div className="flex flex-wrap justify-between gap-2">
                  <WaxSealBadge label={site.site_type} tone="bronze" />
                  <WaxSealBadge label={site.verification_status} tone="forest" />
                </div>
                <h2 className="font-display text-2xl font-bold">{site.name}</h2>
                <p className="font-sans text-xs text-[var(--text-accent)]">{site.region} · {site.historical_period}</p>
                {site.image && (
                  <AttributedImage
                    imageUrl={site.image.image_url}
                    sourcePageUrl={site.image.source_page_url}
                    creator={site.image.creator}
                    license={site.image.license}
                    caption={site.image.caption}
                    alt={site.name}
                    provider={site.image.provider}
                  />
                )}
                <p className="font-body text-sm">{site.documented_history}</p>
                <CitationPanel source={site.source} isDemonstration={site.is_demonstration} />
                <div className="pt-1">
                  <Link href={`/heritage/${site.id}`} className="font-heading text-xs uppercase tracking-[0.14em] text-[#713C37] underline">
                    Launch 3D Model, Time Travel &amp; Inscriptions →
                  </Link>
                </div>
              </ParchmentCard>
            ))}
          </div>

          <OrnamentalDivider label="Curated Heritage Trails" />
          <div className="grid grid-cols-1 gap-6">
            {trails.map((tr) => (
              <ParchmentCard key={tr.id} accent="gold" className="space-y-3">
                <div className="flex flex-wrap justify-between gap-2">
                  <h3 className="font-display text-2xl font-bold">{tr.title}</h3>
                  <WaxSealBadge label={`~${tr.estimated_duration_hours} hrs · ${tr.region}`} tone="bronze" />
                </div>
                <p className="font-body text-sm text-[#392419]">{tr.description}</p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2">
                  {(tr.stops || []).map((st: any) => (
                    <div key={st.id} className="border border-[#80603A]/50 bg-[#E8D3AA]/50 p-3 text-xs space-y-1">
                      <div className="font-heading font-bold text-[#713C37]">Stop {st.stop_order}: {st.site_name}</div>
                      <p className="font-body">{st.audio_guide_script}</p>
                      <Link href={`/heritage/${st.site_id}`} className="text-[#713C37] underline font-heading uppercase text-[11px]">
                        Inspect Site →
                      </Link>
                    </div>
                  ))}
                </div>
              </ParchmentCard>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
