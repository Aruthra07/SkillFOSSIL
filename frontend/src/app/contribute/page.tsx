"use client";

import React, { useState } from "react";
import Link from "next/link";
import { ArchiveStateBanner, BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { QuillInkIcon } from "@/components/heritage/EngravedIcons";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function ContributePage() {
  const { user, t } = useArchive();
  const [module, setModule] = useState("culture");
  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [attributionName, setAttributionName] = useState("");
  const [sourceTitle, setSourceTitle] = useState("");
  const [sourceType, setSourceType] = useState("Community documentation");
  const [sourceUrl, setSourceUrl] = useState("");
  const [allowPublic, setAllowPublic] = useState(true);
  const [allowAI, setAllowAI] = useState(false);
  const [restrictionNote, setRestrictionNote] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setStatusMsg(null);
    try {
      let sourceId: string | undefined;
      if (sourceTitle.trim()) {
        const src = await apiFetch<{ id: string }>("/provenance/sources", {
          method: "POST",
          body: JSON.stringify({
            title: sourceTitle,
            source_type: sourceType,
            url_or_identifier: sourceUrl,
            attribution: attributionName,
          }),
        });
        sourceId = src.id;
      }

      const res = await apiFetch<any>("/contributions", {
        method: "POST",
        body: JSON.stringify({
          module,
          title,
          summary,
          attribution_name: attributionName,
          source_id: sourceId,
          allow_public_publication: allowPublic,
          allow_ai_processing: allowAI,
          cultural_restriction_note: restrictionNote,
          payload: { submitted_from: "contribute_studio" },
        }),
      });
      setStatusMsg(`Submission '${res.title}' received with status '${res.status}'. View progress in My Contributions.`);
      setTitle("");
      setSummary("");
      setSourceTitle("");
      setSourceUrl("");
    } catch (err: any) {
      setError(err.message || "Submission failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 space-y-6">
      <div className="flex items-center gap-4">
        <QuillInkIcon size={44} />
        <div>
          <WaxSealBadge label={t.navCommunity} tone="burgundy" />
          <h1 className="font-display text-4xl font-bold mt-1">{t.contributeTitle}</h1>
        </div>
      </div>

      {!user ? (
        <ParchmentCard accent="burgundy" className="space-y-4">
          <p className="font-body text-sm text-[#211811]">
            To ensure attribution, withdrawable consent, and provenance tracking, contributors sign in before submitting cultural records, crafts, or heritage notes.
          </p>
          <div className="flex gap-3">
            <BrassButton href="/login" variant="primary">Sign In to Contribute</BrassButton>
            <BrassButton href="/register" variant="secondary">Register Contributor Account</BrassButton>
          </div>
        </ParchmentCard>
      ) : (
        <ParchmentCard accent="gold">
          {statusMsg && <ArchiveStateBanner kind="info" message={statusMsg} />}
          {error && <ArchiveStateBanner kind="error" message={error} />}

          <form onSubmit={handleSubmit} className="space-y-4 mt-3">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block font-heading text-xs uppercase tracking-wider mb-1">Archive Module</label>
                <select
                  value={module}
                  onChange={(e) => setModule(e.target.value)}
                  className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-sm"
                >
                  <option value="culture">CultureGraph — Cultural Record</option>
                  <option value="skill">SkillFossil — Traditional Skill</option>
                  <option value="heritage">HeritageAR — Historical Place</option>
                  <option value="memory_bridge">MemoryBridge — Oral History Note</option>
                </select>
              </div>
              <div>
                <label className="block font-heading text-xs uppercase tracking-wider mb-1">Attribution Preference / Name</label>
                <input
                  value={attributionName}
                  onChange={(e) => setAttributionName(e.target.value)}
                  placeholder={user.profile.display_name}
                  className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div>
              <label className="block font-heading text-xs uppercase tracking-wider mb-1">Record Title</label>
              <input
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Sungudi Tie-Dye Technique of Madurai"
                className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-sm"
              />
            </div>

            <div>
              <label className="block font-heading text-xs uppercase tracking-wider mb-1">Documentation &amp; Historical Context</label>
              <textarea
                required
                rows={4}
                value={summary}
                onChange={(e) => setSummary(e.target.value)}
                placeholder="Describe materials, practitioners, regional context, and known uncertainties..."
                className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-sm"
              />
            </div>

            <div className="border border-[#80603A]/50 bg-[#E8D3AA]/50 p-4 space-y-3">
              <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">Provenance Source (Recommended)</h2>
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <input
                  value={sourceTitle}
                  onChange={(e) => setSourceTitle(e.target.value)}
                  placeholder="Source title or elder interview note"
                  className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-xs sm:col-span-2"
                />
                <select
                  value={sourceType}
                  onChange={(e) => setSourceType(e.target.value)}
                  className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-xs"
                >
                  <option>Community documentation</option>
                  <option>Oral history</option>
                  <option>Academic publication</option>
                  <option>Museum record</option>
                  <option>Government archive</option>
                  <option>Archaeological report</option>
                  <option>Primary historical document</option>
                </select>
              </div>
              <input
                value={sourceUrl}
                onChange={(e) => setSourceUrl(e.target.value)}
                placeholder="Archival identifier, DOI, or URL (leave blank if none)"
                className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-xs"
              />
            </div>

            <div className="border border-[#713C37]/40 bg-[#F4E8CE] p-4 space-y-2 text-xs">
              <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">Separated Consent Controls</h2>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={allowPublic} onChange={(e) => setAllowPublic(e.target.checked)} />
                <span>I consent to public archival publication after editorial review.</span>
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={allowAI} onChange={(e) => setAllowAI(e.target.checked)} />
                <span>Allow AI-assisted indexing/summarization (never used for model training without explicit authorization).</span>
              </label>
              <input
                value={restrictionNote}
                onChange={(e) => setRestrictionNote(e.target.value)}
                placeholder="Optional community protocol or cultural restriction note"
                className="w-full border border-[#80603A] bg-[#E8D3AA]/40 px-3 py-1.5 text-xs"
              />
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3">
              <Link href="/contributions" className="font-heading text-xs uppercase text-[#713C37] underline">
                View My Submission History →
              </Link>
              <BrassButton type="submit" disabled={submitting}>
                {submitting ? "Submitting for Review..." : "Submit Contribution"}
              </BrassButton>
            </div>
          </form>
        </ParchmentCard>
      )}
    </div>
  );
}
