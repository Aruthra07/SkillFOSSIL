"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArchiveStateBanner, BrassButton, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { BrassCompassIcon } from "@/components/heritage/EngravedIcons";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function PublicDiscoverPage() {
  const { t } = useArchive();
  const [data, setData] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [region, setRegion] = useState("");
  const [category, setCategory] = useState("");

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (region) params.set("region", region);
      if (category) params.set("category", category);
      const res = await apiFetch<any>(`/discovery/hall?${params.toString()}`, { skipAuth: true });
      setData(res);
    } catch (e: any) {
      setError(e.message || "Unable to load public discovery records.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [region, category]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#80603A]/50 pb-6">
        <div className="flex items-center gap-4">
          <BrassCompassIcon size={44} />
          <div>
            <p className="font-heading text-xs uppercase tracking-[0.2em] text-[var(--text-accent)]">{t.discoverBadge}</p>
            <h1 className="font-display text-4xl font-bold">{t.discoverTitle}</h1>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <input
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            placeholder="Filter by region (e.g. Tamil Nadu)"
            className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-xs font-sans text-[#211811]"
          />
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-xs font-sans text-[#211811]"
          >
            <option value="">All Cultural Categories</option>
            <option value="Handloom and textiles">Handloom and textiles</option>
            <option value="Traditional crafts">Traditional crafts</option>
            <option value="Folk arts">Folk arts</option>
          </select>
        </div>
      </div>

      {loading && <ArchiveStateBanner kind="loading" message={t.loadingText} />}
      {error && <ArchiveStateBanner kind="error" message={error} onRetry={load} />}

      {data && (
        <>
          <OrnamentalDivider label="Cultural Traditions" />
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
            {(data.recent_cultural_records || []).map((rec: any) => (
              <ParchmentCard key={rec.id} accent="gold" className="space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <WaxSealBadge label={rec.verification_status} tone="forest" />
                  {rec.is_demonstration && <WaxSealBadge label="Demonstration" tone="bronze" />}
                </div>
                <h2 className="font-display text-2xl font-bold text-[#211811]">{rec.name}</h2>
                <p className="font-sans text-xs uppercase tracking-wider text-[#713C37]">{rec.category} · {rec.region}</p>
                <p className="font-annotation text-xs italic text-[#898071]">{rec.period_label}</p>
                <div className="pt-2">
                  <Link href={`/culture/${rec.id}`} className="font-heading text-xs uppercase tracking-[0.14em] text-[#713C37] underline">
                    Inspect Cultural Record →
                  </Link>
                </div>
              </ParchmentCard>
            ))}
          </div>

          <OrnamentalDivider label="Traditional Skills &amp; Monuments" />
          <div className="grid grid-cols-1 gap-6 md:grid-cols-3">
            {(data.skills_showcase || []).map((sk: any) => (
              <ParchmentCard key={sk.id} accent="forest" className="space-y-2">
                <WaxSealBadge label="SkillFossil" tone="forest" />
                <h3 className="font-display text-xl font-bold">{sk.name}</h3>
                <p className="font-sans text-xs text-[#392419]">{sk.category} · {sk.region}</p>
                <Link href={`/skills/${sk.id}`} className="inline-block pt-2 font-heading text-xs uppercase text-[#45513A] underline">
                  Open Skill Folio →
                </Link>
              </ParchmentCard>
            ))}
            {(data.heritage_locations || []).map((site: any) => (
              <ParchmentCard key={site.id} accent="burgundy" className="space-y-2">
                <WaxSealBadge label="HeritageAR" tone="burgundy" />
                <h3 className="font-display text-xl font-bold">{site.name}</h3>
                <p className="font-sans text-xs text-[#392419]">{site.region} · {site.historical_period}</p>
                <Link href={`/heritage/${site.id}`} className="inline-block pt-2 font-heading text-xs uppercase text-[#713C37] underline">
                  Explore 3D &amp; Inscriptions →
                </Link>
              </ParchmentCard>
            ))}
          </div>

          <div className="pt-4 flex flex-wrap gap-3">
            <BrassButton href="/search" variant="primary">{t.linkSearch}</BrassButton>
            <BrassButton href="/register" variant="secondary">{t.linkRegister}</BrassButton>
          </div>
        </>
      )}
    </div>
  );
}
