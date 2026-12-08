"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { ArchiveStateBanner, AttributedImage, BrassButton, CitationPanel, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { KnowledgeGraphCanvas } from "@/components/culture/KnowledgeGraphCanvas";
import { ImmersiveBookReader } from "@/components/reading/ImmersiveBookReader";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function CulturalRecordDetailPage() {
  const params = useParams<{ id: string }>();
  const { user, t } = useArchive();
  const [record, setRecord] = useState<any | null>(null);
  const [graph, setGraph] = useState<{ nodes: any[]; edges: any[] }>({ nodes: [], edges: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [bookMode, setBookMode] = useState(false);
  const [corrField, setCorrField] = useState("historical_context");
  const [corrValue, setCorrValue] = useState("");
  const [corrReason, setCorrReason] = useState("");

  useEffect(() => {
    if (!params?.id) return;
    apiFetch<any>(`/culture/records/${params.id}`, { skipAuth: true })
      .then((res) => {
        setRecord(res.record);
        setGraph(res.graph || { nodes: [], edges: [] });
      })
      .catch((e) => setError(e.message || "Record not found."))
      .finally(() => setLoading(false));
  }, [params?.id]);

  const handleBookmark = async () => {
    if (!record) return;
    try {
      await apiFetch("/bookmarks", {
        method: "POST",
        body: JSON.stringify({ module: "culture", item_id: record.id, title: record.name }),
      });
      setSavedMsg("Saved to your Discoveries ledger.");
    } catch (e: any) {
      setSavedMsg(e.message);
    }
  };

  const handleCorrection = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!record) return;
    try {
      await apiFetch("/corrections", {
        method: "POST",
        body: JSON.stringify({
          module: "culture",
          entity_id: record.id,
          field_name: corrField,
          proposed_value: corrValue,
          reason: corrReason,
        }),
      });
      setSavedMsg("Correction request submitted for editorial review.");
      setCorrValue("");
      setCorrReason("");
    } catch (e: any) {
      setSavedMsg(e.message);
    }
  };

  if (loading) return <div className="mx-auto max-w-5xl p-8"><ArchiveStateBanner kind="loading" message="Retrieving cultural folio..." /></div>;
  if (error || !record) return <div className="mx-auto max-w-5xl p-8"><ArchiveStateBanner kind="error" message={error || "Record unavailable."} /></div>;

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 space-y-8">
      <ParchmentCard accent="gold" className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            <WaxSealBadge label={record.category} tone="bronze" />
            <WaxSealBadge label={record.verification_status} tone="forest" />
            {record.is_demonstration && <WaxSealBadge label="Demonstration Entry" tone="burgundy" />}
          </div>
          <div className="flex gap-2">
            <BrassButton variant="primary" onClick={() => setBookMode((b) => !b)}>
              {bookMode ? t.readerReturn : t.journalReadStory}
            </BrassButton>
            {user && (
              <BrassButton variant="secondary" onClick={handleBookmark}>
                {t.saveBtn}
              </BrassButton>
            )}
          </div>
        </div>

        {(record.media_urls || []).length > 0 && typeof record.media_urls[0] === "object" && (
          <AttributedImage
            imageUrl={record.media_urls[0].image_url}
            sourcePageUrl={record.media_urls[0].source_page_url}
            creator={record.media_urls[0].creator}
            license={record.media_urls[0].license}
            caption={record.media_urls[0].caption}
            alt={record.name}
            provider={record.media_urls[0].provider}
          />
        )}

        {bookMode && (
          <ImmersiveBookReader
            storyType="culture"
            storyId={record.id}
            title={record.name}
            subtitle={`${record.category} · ${record.region} · ${record.period_label}`}
            paragraphs={[
              record.description,
              record.historical_context || "Historical context continues under archival research.",
              `Materials documented: ${(record.materials || []).join(", ") || "Awaiting documentation"}. Techniques documented: ${(record.techniques || []).join(", ") || "Awaiting documentation"}.`,
            ]}
            sourceCredit={record.source?.title}
            sourceUrl={record.source?.url_or_identifier}
            onClose={() => setBookMode(false)}
          />
        )}

        {savedMsg && <ArchiveStateBanner kind="info" message={savedMsg} />}

        <h1 className="font-display text-4xl font-bold text-[#211811]">{record.name}</h1>
        <p className="font-sans text-xs uppercase tracking-wider text-[#713C37]">
          {record.region} · Primary Language: {record.language} · {record.period_label} ({record.date_precision})
        </p>
        <p className="font-body text-base leading-relaxed text-[#211811]">{record.description}</p>
        {record.historical_context && (
          <div className="border-t border-[#80603A]/40 pt-4">
            <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[#392419] mb-1">Historical Context</h2>
            <p className="font-body text-sm text-[#392419]">{record.historical_context}</p>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2 text-xs">
          <div className="border border-[#80603A]/50 bg-[#E8D3AA]/50 p-3">
            <strong className="font-heading uppercase text-[#713C37]">Materials</strong>
            <p className="mt-1">{record.materials.join(", ") || "Not specified"}</p>
          </div>
          <div className="border border-[#80603A]/50 bg-[#E8D3AA]/50 p-3">
            <strong className="font-heading uppercase text-[#713C37]">Techniques</strong>
            <p className="mt-1">{record.techniques.join(", ") || "Not specified"}</p>
          </div>
          <div className="border border-[#80603A]/50 bg-[#E8D3AA]/50 p-3">
            <strong className="font-heading uppercase text-[#713C37]">Communities</strong>
            <p className="mt-1">{record.communities.join(", ") || "Community attribution pending"}</p>
          </div>
        </div>

        <CitationPanel source={record.source} isDemonstration={record.is_demonstration} />
      </ParchmentCard>

      {graph.nodes.length > 0 && (
        <>
          <OrnamentalDivider label="Connected Knowledge Graph" />
          <KnowledgeGraphCanvas nodes={graph.nodes} edges={graph.edges} />
        </>
      )}

      {user && (
        <ParchmentCard accent="burgundy" className="space-y-3">
          <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">Propose a Sourced Correction</h2>
          <form onSubmit={handleCorrection} className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
            <select value={corrField} onChange={(e) => setCorrField(e.target.value)} className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2">
              <option value="historical_context">Historical Context</option>
              <option value="materials">Materials</option>
              <option value="techniques">Techniques</option>
              <option value="period_label">Period / Dating</option>
            </select>
            <input required value={corrValue} onChange={(e) => setCorrValue(e.target.value)} placeholder="Proposed correction" className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
            <input required value={corrReason} onChange={(e) => setCorrReason(e.target.value)} placeholder="Source / rationale" className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
            <div className="sm:col-span-3 flex justify-end">
              <BrassButton type="submit" variant="secondary">Submit Correction Request</BrassButton>
            </div>
          </form>
        </ParchmentCard>
      )}
    </div>
  );
}
