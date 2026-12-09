"use client";

import React, { useEffect, useState } from "react";
import { ArchiveStateBanner, BrassButton, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { MagnifyingGlassIcon, VintageCameraIcon } from "@/components/heritage/EngravedIcons";
import { apiFetch, getApiOrigin, normalizeMediaUrl } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

function EchoImagePreview({ signedUrl, alt }: { signedUrl: string; alt: string }) {
  const src = normalizeMediaUrl(signedUrl);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    setFailed(false);
  }, [src]);

  if (!src || failed) {
    return (
      <div className="flex items-center gap-3 border border-[var(--border-primary)] bg-[var(--surface-elevated)] p-4 text-xs text-[var(--text-muted)]">
        <VintageCameraIcon size={28} />
        <span>Uploaded image preview unavailable. If hosting uses ephemeral storage, configure S3 for persistent uploads.</span>
      </div>
    );
  }
  return (
    // eslint-disable-next-line @next/next/no-img-element
    <img
      src={src}
      alt={alt}
      loading="lazy"
      onError={() => setFailed(true)}
      className="max-h-56 border border-[#80603A] object-cover"
    />
  );
}

export default function EchoArchiveWorkspacePage() {
  const { user, loading: authLoading, t } = useArchive();
  const [memories, setMemories] = useState<any[]>([]);
  const [searchResults, setSearchResults] = useState<any[] | null>(null);
  const [capabilities, setCapabilities] = useState<any | null>(null);
  const [query, setQuery] = useState("");
  const [mediaFilter, setMediaFilter] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  // Upload form
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [collection, setCollection] = useState("Family Archive");
  const [locationLabel, setLocationLabel] = useState("");
  const [peopleLabels, setPeopleLabels] = useState("");
  const [topics, setTopics] = useState("");
  const [transcriptText, setTranscriptText] = useState("");

  const loadMemories = async () => {
    if (!user) return;
    setLoading(true);
    try {
      const p = new URLSearchParams();
      if (mediaFilter) p.set("media_kind", mediaFilter);
      const [memRes, capRes] = await Promise.all([
        apiFetch<{ items: any[] }>(`/echo/memories?${p.toString()}`),
        apiFetch<any>("/echo/capabilities"),
      ]);
      setMemories(memRes.items || []);
      setCapabilities(capRes);
    } catch (e: any) {
      setError(e.message || "Could not load private memories.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadMemories();
  }, [user, mediaFilter]);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    setError(null);
    setStatusMsg(null);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("title", title);
      form.append("description", description);
      form.append("personal_collection", collection);
      form.append("location_label", locationLabel);
      form.append("people_labels", peopleLabels);
      form.append("topics", topics);
      form.append("transcript_text", transcriptText);
      const created = await apiFetch<any>("/echo/upload", { method: "POST", body: form });
      setStatusMsg(`Memory '${created.title}' archived privately and indexed.`);
      setFile(null);
      setTitle("");
      setDescription("");
      setTranscriptText("");
      await loadMemories();
    } catch (e: any) {
      setError(e.message || "Upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) {
      setSearchResults(null);
      return;
    }
    setLoading(true);
    try {
      const res = await apiFetch<{ results: any[] }>(`/echo/search?q=${encodeURIComponent(query.trim())}`);
      setSearchResults(res.results || []);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (memoryId: string) => {
    try {
      await apiFetch(`/echo/memories/${memoryId}`, { method: "DELETE" });
      setStatusMsg("Memory permanently deleted from private vault.");
      await loadMemories();
    } catch (e: any) {
      setError(e.message);
    }
  };

  if (authLoading) return <div className="mx-auto max-w-5xl p-8"><ArchiveStateBanner kind="loading" message="Verifying private vault session..." /></div>;
  if (!user) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-12">
        <ParchmentCard accent="burgundy" className="space-y-4">
          <WaxSealBadge label="Private Vault Access" tone="burgundy" showEmblem />
          <h1 className="font-display text-3xl font-bold">Sign In to Enter Your EchoArchive</h1>
          <p className="font-body text-sm text-[#392419]">
            EchoArchive stores personal photographs, videos, voice recordings, and documents privately per account.
          </p>
          <div className="flex gap-3">
            <BrassButton href="/login" variant="primary">Sign In</BrassButton>
            <BrassButton href="/echo/intro" variant="secondary">Read About EchoArchive</BrassButton>
          </div>
        </ParchmentCard>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#80603A]/50 pb-6">
        <div className="flex items-center gap-4">
          <VintageCameraIcon size={44} />
          <div>
            <WaxSealBadge label={`02 · ${t.prodEchoArchive}`} tone="burgundy" showEmblem />
            <h1 className="font-display text-4xl font-bold mt-1">{t.echoWorkspaceTitle}</h1>
          </div>
        </div>
        {capabilities && (
          <div className="text-right font-sans text-[11px] text-[#392419]">
            <div>Storage: {capabilities.storage.provider} (Signed URLs Active)</div>
            <div>
              OCR Binary: {capabilities.media_processing.tesseract_ocr_available ? "Available" : "Host fallback (metadata + PDF/DOCX text)"} ·
              FFmpeg: {capabilities.media_processing.ffmpeg_available ? "Available" : "Host fallback"}
            </div>
          </div>
        )}
      </div>

      {statusMsg && <ArchiveStateBanner kind="info" message={statusMsg} />}
      {error && <ArchiveStateBanner kind="error" message={error} />}

      {/* Natural Language Semantic Search */}
      <ParchmentCard accent="gold" className="space-y-3">
        <div className="flex items-center gap-2">
          <MagnifyingGlassIcon size={24} />
          <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">Natural-Language Memory Search</h2>
        </div>
        <form onSubmit={handleSearch} className="flex flex-col sm:flex-row gap-3">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder='e.g. "Find the audio where my grandfather discussed farming"'
            className="flex-1 border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-sm"
          />
          <BrassButton type="submit">Search Memories</BrassButton>
          {searchResults !== null && (
            <BrassButton type="button" variant="secondary" onClick={() => { setSearchResults(null); setQuery(""); }}>
              Clear
            </BrassButton>
          )}
        </form>
      </ParchmentCard>

      {searchResults !== null && (
        <div className="space-y-4">
          <OrnamentalDivider label={`Semantic Search Results (${searchResults.length})`} />
          {searchResults.length === 0 ? (
            <ArchiveStateBanner kind="empty" message="No matching private memories were found for that query." />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {searchResults.map((hit, idx) => (
                <ParchmentCard key={idx} accent="burgundy" className="space-y-2">
                  <div className="flex items-center justify-between">
                    <WaxSealBadge label={`Relevance ${Math.round(hit.score * 100)}%`} tone="forest" />
                    {hit.timestamp_sec !== null && (
                      <span className="font-sans text-xs text-[#713C37]">Timestamp: {Math.round(hit.timestamp_sec)}s</span>
                    )}
                  </div>
                  <h3 className="font-display text-2xl font-bold">{hit.memory.title}</h3>
                  <p className="font-body text-xs text-[#392419]">{hit.matched_excerpt}</p>
                  {hit.memory.asset?.signed_url && (
                    <a
                      href={`${getApiOrigin()}${hit.memory.asset.signed_url}`}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-block font-heading text-xs uppercase text-[#713C37] underline"
                    >
                      Open Original File (Signed URL) →
                    </a>
                  )}
                </ParchmentCard>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Upload & Vault Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        <ParchmentCard accent="burgundy" className="lg:col-span-5 space-y-3">
          <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">Deposit a New Memory</h2>
          <form onSubmit={handleUpload} className="space-y-3 text-xs">
            <input
              type="file"
              required
              accept=".jpg,.jpeg,.png,.webp,.mp4,.mov,.mp3,.wav,.webm,.pdf,.docx,.txt,.md"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="w-full border border-[#80603A] bg-[#F4E8CE] p-2"
            />
            <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Memory Title" className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
            <textarea rows={2} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Context or story behind this memory" className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
            <div className="grid grid-cols-2 gap-2">
              <select value={collection} onChange={(e) => setCollection(e.target.value)} className="border border-[#80603A] bg-[#F4E8CE] px-2 py-2">
                <option>Family Archive</option>
                <option>Travel Memories</option>
                <option>College Memories</option>
                <option>Project Archive</option>
                <option>Personal Milestones</option>
                <option>Audio Diaries</option>
                <option>Event Collections</option>
              </select>
              <input value={locationLabel} onChange={(e) => setLocationLabel(e.target.value)} placeholder="Location (optional)" className="border border-[#80603A] bg-[#F4E8CE] px-2 py-2" />
            </div>
            <input value={peopleLabels} onChange={(e) => setPeopleLabels(e.target.value)} placeholder="People labels (comma-separated)" className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
            <input value={topics} onChange={(e) => setTopics(e.target.value)} placeholder="Topics (comma-separated)" className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
            <textarea rows={2} value={transcriptText} onChange={(e) => setTranscriptText(e.target.value)} placeholder="Optional transcript or spoken notes for audio/video" className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
            <BrassButton type="submit" disabled={uploading} className="w-full">
              {uploading ? "Encrypting & Indexing..." : "Archive Privately"}
            </BrassButton>
          </form>
        </ParchmentCard>

        <div className="lg:col-span-7 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[#392419]">Your Archived Memories ({memories.length})</h2>
            <select value={mediaFilter} onChange={(e) => setMediaFilter(e.target.value)} className="border border-[#80603A] bg-[#F4E8CE] px-3 py-1.5 text-xs">
              <option value="">All Media Types</option>
              <option value="image">Photographs</option>
              <option value="video">Videos</option>
              <option value="audio">Audio</option>
              <option value="document">Documents</option>
            </select>
          </div>

          {loading ? (
            <ArchiveStateBanner kind="loading" message="Loading private memories..." />
          ) : memories.length === 0 ? (
            <ArchiveStateBanner kind="empty" message="Your EchoArchive is empty. Upload a photograph, recording, or document on the left." />
          ) : (
            <div className="space-y-4">
              {memories.map((m) => (
                <ParchmentCard key={m.id} accent="gold" className="space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <WaxSealBadge label={`${m.asset?.media_kind || "memory"} · ${m.personal_collection}`} tone="bronze" />
                    <WaxSealBadge label={m.visibility} tone="burgundy" />
                  </div>
                  <h3 className="font-display text-2xl font-bold">{m.title}</h3>
                  {m.description && <p className="font-body text-sm text-[#392419]">{m.description}</p>}
                  {m.asset?.media_kind === "image" && m.asset?.signed_url && (
                    <EchoImagePreview signedUrl={m.asset.signed_url} alt={m.title} />
                  )}
                  {m.asset?.media_kind === "audio" && m.asset?.signed_url && (
                    <audio controls src={`${getApiOrigin()}${m.asset.signed_url}`} className="w-full" />
                  )}
                  {m.asset?.media_kind === "video" && m.asset?.signed_url && (
                    <video controls src={`${getApiOrigin()}${m.asset.signed_url}`} className="max-h-56 w-full border border-[#80603A]" />
                  )}
                  {m.asset?.processing_notes && (
                    <p className="font-annotation text-xs italic text-[#898071]">{m.asset.processing_notes}</p>
                  )}
                  <div className="flex flex-wrap items-center justify-between gap-2 pt-2">
                    {m.asset?.signed_url && (
                      <a href={`${getApiOrigin()}${m.asset.signed_url}`} target="_blank" rel="noreferrer" className="font-heading text-xs uppercase text-[#713C37] underline">
                        Download Original
                      </a>
                    )}
                    <button onClick={() => handleDelete(m.id)} className="font-heading text-xs uppercase text-[#713C37] hover:underline">
                      Delete Permanently
                    </button>
                  </div>
                </ParchmentCard>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
