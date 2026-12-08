"use client";

import React, { useEffect, useState } from "react";
import { ArchiveStateBanner, BrassButton, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { AncientBooksIcon } from "@/components/heritage/EngravedIcons";
import { ImmersiveBookReader } from "@/components/reading/ImmersiveBookReader";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

const JOURNAL_SECTIONS = [
  { key: "", labelKey: "journalAllSections" },
  { key: "Latest Discoveries", labelKey: "journalSecLatest" },
  { key: "History & Archaeology", labelKey: "journalSecArch" },
  { key: "Art & Architecture", labelKey: "journalSecArt" },
  { key: "Traditional Crafts", labelKey: "journalSecCrafts" },
  { key: "Cultural Preservation", labelKey: "journalSecPreservation" },
  { key: "GI Heritage", labelKey: "journalSecGI" },
  { key: "Research & Publications", labelKey: "journalSecResearch" },
  { key: "Regional Stories", labelKey: "journalSecRegional" },
] as const;

export default function HeritageJournalPage() {
  const { user, t } = useArchive();
  const [articles, setArticles] = useState<any[]>([]);
  const [sources, setSources] = useState<any[]>([]);
  const [lastSynced, setLastSynced] = useState<string | null>(null);
  const [staleWarning, setStaleWarning] = useState(false);
  const [failedSources, setFailedSources] = useState<any[]>([]);
  const [catFilter, setCatFilter] = useState("");
  const [sourceFilter, setSourceFilter] = useState("");
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [hasMore, setHasMore] = useState(false);
  const [nextOffset, setNextOffset] = useState<number | null>(null);
  const [totalArticles, setTotalArticles] = useState(0);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [readingArticle, setReadingArticle] = useState<any | null>(null);

  const loadJournal = async (offset = 0, append = false) => {
    if (append) setLoadingMore(true);
    else setLoading(true);
    setError(null);
    try {
      const sp = new URLSearchParams();
      sp.set("limit", "12");
      sp.set("offset", String(offset));
      if (catFilter && catFilter !== "Latest Discoveries" && catFilter !== "GI Heritage") {
        sp.set("category", catFilter);
      }
      const effectiveQ = q.trim() || (catFilter === "GI Heritage" ? "heritage" : "");
      if (effectiveQ) sp.set("q", effectiveQ);
      if (sourceFilter) sp.set("source_id", sourceFilter);
      const [artRes, srcRes] = await Promise.all([
        apiFetch<any>(`/dispatch/articles?${sp.toString()}`, { skipAuth: true }),
        apiFetch<{ items: any[] }>("/dispatch/sources", { skipAuth: true }),
      ]);
      setArticles((prev) => (append ? [...prev, ...(artRes.items || [])] : artRes.items || []));
      setHasMore(Boolean(artRes.has_more));
      setNextOffset(artRes.next_offset ?? null);
      setTotalArticles(artRes.total || 0);
      setLastSynced(artRes.last_successful_sync || null);
      setStaleWarning(Boolean(artRes.stale_warning));
      setFailedSources(artRes.failed_sources || []);
      setSources(srcRes.items || []);
    } catch (e: any) {
      setError(e.message || "Could not load Heritage Journal.");
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  };

  useEffect(() => {
    loadJournal();
  }, [catFilter, sourceFilter]);

  const handleSyncFeeds = async () => {
    setSyncing(true);
    setError(null);
    try {
      const res = await apiFetch<any>("/dispatch/sync", { method: "POST", skipAuth: true });
      setStatusMsg(`${t.journalLastSynced}: +${res.added_total} new dispatches.`);
      await loadJournal();
    } catch (e: any) {
      setError(e.message || "Journal synchronization encountered an error.");
    } finally {
      setSyncing(false);
    }
  };

  const handleSaveStory = async (art: any) => {
    try {
      await apiFetch("/dispatch/saved-stories", {
        method: "POST",
        body: JSON.stringify({
          story_type: "journal_article",
          story_id: art.id,
          title: art.title,
          source_url: art.canonical_url,
        }),
      });
      setStatusMsg(`Saved '${art.title}'.`);
    } catch (e: any) {
      setError(e.message || t.signInRequired);
    }
  };

  if (readingArticle) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
        <ImmersiveBookReader
          storyType="journal_article"
          storyId={readingArticle.id}
          title={readingArticle.title}
          subtitle={`${readingArticle.publisher_name} · ${readingArticle.category}`}
          paragraphs={[
            readingArticle.excerpt || "Excerpt archived from verified publisher feed.",
            `Published by ${readingArticle.publisher_name}. Full article text remains hosted on the original publisher's domain to respect copyright.`,
          ]}
          sourceCredit={readingArticle.publisher_name}
          sourceUrl={readingArticle.canonical_url}
          onClose={() => setReadingArticle(null)}
        />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 space-y-8">
      {/* Antique Newspaper Masthead */}
      <div className="border-y-2 border-[var(--border-primary)] py-6 text-center space-y-2">
        <div className="flex justify-center items-center gap-3">
          <AncientBooksIcon size={36} />
          <WaxSealBadge label={t.navCompendium} tone="burgundy" showEmblem />
        </div>
        <h1 className="font-display text-4xl sm:text-6xl font-bold tracking-tight">
          {t.journalTitle}
        </h1>
        <p className="font-annotation text-sm italic text-[var(--text-secondary)] max-w-2xl mx-auto">
          {t.journalSubtitle}
        </p>
        {lastSynced && (
          <p className="font-sans text-[11px] uppercase tracking-wider text-[var(--text-muted)]">
            {t.journalLastSynced}: {new Date(lastSynced).toLocaleString()}
          </p>
        )}
      </div>

      {/* Editorial Section Tabs (All 8 Heritage Journal Sections) */}
      <div className="flex flex-wrap gap-2">
        {JOURNAL_SECTIONS.map((sec) => (
          <button
            key={sec.labelKey}
            onClick={() => setCatFilter(sec.key)}
            className={`border px-3 py-1.5 font-heading text-xs uppercase tracking-wider ${
              catFilter === sec.key ? "border-[var(--accent-gold)] bg-[var(--btn-primary-bg)] text-[var(--btn-primary-text)]" : "border-[var(--border-primary)] bg-[var(--surface-card)]"
            }`}
          >
            {t[sec.labelKey]}
          </button>
        ))}
      </div>

      <ParchmentCard accent="gold" className="flex flex-wrap items-center justify-between gap-3">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            loadJournal();
          }}
          className="flex flex-wrap gap-2 flex-1"
        >
          <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t.journalSearchPlaceholder} className="border px-3 py-2 text-xs min-w-[200px]" />
          <select value={sourceFilter} onChange={(e) => setSourceFilter(e.target.value)} className="border px-3 py-2 text-xs">
            <option value="">{t.journalAllSources}</option>
            {sources.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          <BrassButton type="submit" variant="secondary">{t.navExplore}</BrassButton>
        </form>
        <BrassButton onClick={handleSyncFeeds} disabled={syncing}>
          {syncing ? t.journalSyncing : t.journalSyncBtn}
        </BrassButton>
      </ParchmentCard>

      {staleWarning && <ArchiveStateBanner kind="info" message={t.journalStaleWarning} />}
      {failedSources.length > 0 && (
        <ArchiveStateBanner
          kind="info"
          message={`Temporary source notices: ${failedSources.map((f) => `${f.name} (${f.last_error || "unreachable"})`).join("; ")}`}
        />
      )}
      {statusMsg && <ArchiveStateBanner kind="info" message={statusMsg} />}
      {loading && <ArchiveStateBanner kind="loading" message={t.loadingText} />}
      {error && <ArchiveStateBanner kind="error" message={error} onRetry={loadJournal} />}

      {!loading && articles.length === 0 ? (
        <ParchmentCard accent="burgundy" className="space-y-3">
          <p className="font-body text-sm">{t.journalEmpty}</p>
          <div className="flex flex-wrap gap-2">
            <BrassButton type="button" onClick={handleSyncFeeds} disabled={syncing}>
              {syncing ? t.journalSyncing : t.journalSyncBtn}
            </BrassButton>
            {(q || catFilter || sourceFilter) && (
              <BrassButton
                type="button"
                variant="secondary"
                onClick={() => {
                  setQ("");
                  setCatFilter("");
                  setSourceFilter("");
                }}
              >
                Reset Journal Filters
              </BrassButton>
            )}
          </div>
        </ParchmentCard>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {articles.map((art) => (
              <ParchmentCard key={art.id} accent="gold" className="flex flex-col justify-between space-y-3">
                <div className="space-y-2">
                  <div className="flex flex-wrap justify-between gap-2">
                    <WaxSealBadge label={art.category} tone="bronze" />
                    {art.region_tag && <WaxSealBadge label={art.region_tag} tone="forest" />}
                  </div>
                  <h2 className="font-display text-2xl font-bold leading-snug">{art.title}</h2>
                  <div className="font-annotation text-xs italic text-[var(--text-accent)] space-y-0.5">
                    <div>{art.publisher_name}</div>
                    <div>
                      {art.published_at ? `${t.journalPublishedOn}: ${new Date(art.published_at).toLocaleDateString()}` : "Publication date unstated by source"}
                      {" · "}
                      {t.journalFetchedOn}: {new Date(art.retrieved_at).toLocaleDateString()}
                    </div>
                  </div>
                  <details className="text-xs">
                    <summary className="cursor-pointer font-annotation italic text-[var(--text-accent)]">
                      Read Excerpt Summary +
                    </summary>
                    <p className="mt-2 font-body text-sm text-[var(--text-secondary)]">{art.excerpt}</p>
                  </details>
                </div>
                <div className="border-t border-[var(--border-subtle)] pt-3 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <BrassButton variant="secondary" onClick={() => setReadingArticle(art)} className="px-3 py-1 text-[11px]">
                    {t.journalReadStory}
                  </BrassButton>
                  <div className="flex gap-3">
                    {user && (
                      <button onClick={() => handleSaveStory(art)} className="font-heading uppercase text-[var(--text-accent)] underline">
                        {t.journalSave}
                      </button>
                    )}
                    <a href={art.canonical_url} target="_blank" rel="noreferrer" className="font-heading uppercase text-[var(--text-accent)] underline">
                      {t.journalPublisher} ↗
                    </a>
                  </div>
                </div>
              </ParchmentCard>
            ))}
          </div>
          {hasMore && nextOffset !== null && (
            <div className="flex justify-center pt-4">
              <BrassButton type="button" variant="primary" disabled={loadingMore} onClick={() => loadJournal(nextOffset, true)}>
                {loadingMore ? t.loadingText : `${t.journalLoadMore} (${totalArticles - articles.length})`}
              </BrassButton>
            </div>
          )}
        </>
      )}

      <OrnamentalDivider label={t.journalAllSources} />
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
        {sources.map((s) => (
          <ParchmentCard key={s.id} className="space-y-1 p-4">
            <div className="flex justify-between gap-2">
              <strong className="font-heading text-[var(--text-accent)]">{s.name}</strong>
              <WaxSealBadge label={s.reliability_status} tone={s.reliability_status === "Active" ? "forest" : "burgundy"} />
            </div>
            <p className="text-[var(--text-secondary)]">{s.license_note}</p>
            {s.last_fetched_at && (
              <p className="text-[var(--text-muted)]">{t.journalLastSynced}: {new Date(s.last_fetched_at).toLocaleString()}</p>
            )}
            {s.last_error && <p className="text-[var(--text-accent)] italic">{s.last_error}</p>}
          </ParchmentCard>
        ))}
      </div>
    </div>
  );
}
