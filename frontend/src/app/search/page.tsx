"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ArchiveStateBanner, BrassButton, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { MagnifyingGlassIcon } from "@/components/heritage/EngravedIcons";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

function SearchInner() {
  const { t } = useArchive();
  const params = useSearchParams();
  const initialQ = params.get("q") || "";
  const [q, setQ] = useState(initialQ);
  const [moduleFilter, setModuleFilter] = useState("");
  const [res, setRes] = useState<any | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runSearch = async (queryText: string) => {
    const clean = queryText.trim();
    if (!clean) {
      setRes(null);
      setError("Please enter a keyword, GI product, place, dish, or heritage topic to search.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const sp = new URLSearchParams({ q: clean });
      if (moduleFilter) sp.set("module", moduleFilter);
      const data = await apiFetch<any>(`/discovery/search?${sp.toString()}`);
      setRes(data);
    } catch (e: any) {
      setError(e.message || "Search failed.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (initialQ) {
      setQ(initialQ);
      runSearch(initialQ);
    }
  }, [initialQ]);

  useEffect(() => {
    if (q.trim()) {
      runSearch(q);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [moduleFilter]);

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 space-y-6">
      <div className="flex items-center gap-4">
        <MagnifyingGlassIcon size={44} />
        <div>
          <WaxSealBadge label={t.navExplore} tone="bronze" />
          <h1 className="font-display text-4xl font-bold mt-1">{t.linkSearch}</h1>
        </div>
      </div>

      <ParchmentCard accent="gold">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            runSearch(q);
          }}
          className="flex flex-col sm:flex-row gap-3"
        >
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder='e.g. "Traditional weaving techniques of Tamil Nadu"'
            className="flex-1 border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-sm"
          />
          <select value={moduleFilter} onChange={(e) => setModuleFilter(e.target.value)} className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-xs">
            <option value="">All Archive Worlds</option>
            <option value="gi">GI Heritage Explorer</option>
            <option value="atlas">Cultural Atlas &amp; Places</option>
            <option value="food">Traditional Food</option>
            <option value="journal">Heritage Journal (RSS)</option>
            <option value="culture">CultureGraph</option>
            <option value="skill">SkillFossil</option>
            <option value="heritage">HeritageAR</option>
            <option value="memory_bridge">MemoryBridge</option>
            <option value="echo">EchoArchive (Your Private Vault)</option>
          </select>
          <BrassButton type="submit">{t.navExplore}</BrassButton>
        </form>
      </ParchmentCard>

      {loading && <ArchiveStateBanner kind="loading" message="Searching across all authorized archival indexes..." />}
      {error && <ArchiveStateBanner kind="error" message={error} />}

      {res && (
        <>
          <OrnamentalDivider label={`${res.total} Result(s) Found`} />
          {res.results.length === 0 ? (
            <ArchiveStateBanner kind="empty" message="No authorized archival records matched your query." />
          ) : (
            <div className="space-y-4">
              {res.results.map((item: any, idx: number) => (
                <ParchmentCard key={idx} accent="burgundy" className="space-y-2">
                  <div className="flex flex-wrap justify-between gap-2">
                    <WaxSealBadge label={item.module.replace("_", " ")} tone="bronze" />
                    <WaxSealBadge label={`${item.visibility} · ${Math.round(item.score * 100)}%`} tone={item.visibility === "private" ? "burgundy" : "forest"} />
                  </div>
                  <h2 className="font-display text-2xl font-bold">{item.title}</h2>
                  <p className="font-body text-sm text-[#392419]">{item.excerpt}</p>
                  <Link href={item.href} className="inline-block font-heading text-xs uppercase text-[#713C37] underline">
                    Open Record →
                  </Link>
                </ParchmentCard>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

export default function UniversalSearchPage() {
  return (
    <Suspense fallback={<div className="mx-auto max-w-5xl p-8"><ArchiveStateBanner kind="loading" message="Preparing Universal Search..." /></div>}>
      <SearchInner />
    </Suspense>
  );
}
