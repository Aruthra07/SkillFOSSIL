"use client";

import React, { useEffect, useRef, useState } from "react";
import { ArchiveStateBanner, BrassButton, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { ArchivalLanternIcon } from "@/components/heritage/EngravedIcons";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function MemoryBridgeStudioPage() {
  const { user, t } = useArchive();
  const [keepers, setKeepers] = useState<any[]>([]);
  const [selectedKeeper, setSelectedKeeper] = useState<any | null>(null);
  const [interviews, setInterviews] = useState<any[]>([]);
  const [taxonomy, setTaxonomy] = useState<{ categories: string[]; legacy_groups: string[] }>({ categories: [], legacy_groups: [] });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Ask the Knowledge Keeper
  const [askQuestion, setAskQuestion] = useState("");
  const [askResponse, setAskResponse] = useState<any | null>(null);
  const [asking, setAsking] = useState(false);

  // Guided Interview Studio
  const [ivTitle, setIvTitle] = useState("");
  const [ivCategory, setIvCategory] = useState("Work and craftsmanship");
  const [allowAI, setAllowAI] = useState(true);
  const [allowPublic, setAllowPublic] = useState(false);
  const [activeInterview, setActiveInterview] = useState<any | null>(null);
  const [promptQ, setPromptQ] = useState("Could you describe a foundational practice or memory from your life?");
  const [responseText, setResponseText] = useState("");
  const [followups, setFollowups] = useState<string[]>([]);

  // Browser audio recorder
  const [recording, setRecording] = useState(false);
  const [recordedAudioUrl, setRecordedAudioUrl] = useState<string | null>(null);
  const mediaRecRef = useRef<MediaRecorder | null>(null);

  const loadKeepers = async () => {
    setLoading(true);
    try {
      const [kRes, taxRes] = await Promise.all([
        apiFetch<{ items: any[] }>("/memory-bridge/keepers"),
        apiFetch<any>("/memory-bridge/taxonomy", { skipAuth: true }),
      ]);
      setKeepers(kRes.items || []);
      setTaxonomy(taxRes);
      if (kRes.items?.length) {
        await selectKeeper(kRes.items[0].id);
      }
    } catch (e: any) {
      setError(e.message || "Unable to load Knowledge Keepers.");
    } finally {
      setLoading(false);
    }
  };

  const selectKeeper = async (keeperId: string) => {
    try {
      const detail = await apiFetch<any>(`/memory-bridge/keepers/${keeperId}`);
      setSelectedKeeper(detail.keeper);
      setInterviews(detail.interviews || []);
      setAskResponse(null);
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    loadKeepers();
  }, [user]);

  const handleAsk = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedKeeper || !askQuestion.trim()) return;
    setAsking(true);
    try {
      const res = await apiFetch<any>(`/memory-bridge/keepers/${selectedKeeper.id}/ask`, {
        method: "POST",
        body: JSON.stringify({ question: askQuestion }),
      });
      setAskResponse(res);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setAsking(false);
    }
  };

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream);
      const chunks: BlobPart[] = [];
      rec.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunks.push(ev.data);
      };
      rec.onstop = () => {
        const blob = new Blob(chunks, { type: "audio/webm" });
        setRecordedAudioUrl(URL.createObjectURL(blob));
        stream.getTracks().forEach((t) => t.stop());
      };
      mediaRecRef.current = rec;
      rec.start();
      setRecording(true);
    } catch {
      setError("Microphone access unavailable or denied; you can continue capturing written responses below.");
    }
  };

  const stopRecording = () => {
    mediaRecRef.current?.stop();
    setRecording(false);
  };

  const handleStartInterview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedKeeper) return;
    setError(null);
    try {
      const iv = await apiFetch<any>("/memory-bridge/interviews", {
        method: "POST",
        body: JSON.stringify({
          keeper_id: selectedKeeper.id,
          title: ivTitle,
          category: ivCategory,
          allow_ai_processing: allowAI,
          allow_public_publication: allowPublic,
        }),
      });
      setActiveInterview(iv);
      setIvTitle("");
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleAddSegment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeInterview) return;
    try {
      const res = await apiFetch<any>(`/memory-bridge/interviews/${activeInterview.id}/segments`, {
        method: "POST",
        body: JSON.stringify({
          prompt_question: promptQ,
          response_text: responseText,
          start_sec: (activeInterview.segments?.length || 0) * 35,
          end_sec: ((activeInterview.segments?.length || 0) + 1) * 35,
        }),
      });
      setActiveInterview(res.interview);
      setFollowups(res.suggested_followups || []);
      setResponseText("");
    } catch (e: any) {
      setError(e.message);
    }
  };

  const handleExtract = async () => {
    if (!activeInterview) return;
    try {
      const updated = await apiFetch<any>(
        `/memory-bridge/interviews/${activeInterview.id}/extract?publish=${allowPublic}`,
        { method: "POST" }
      );
      setActiveInterview(updated);
      await selectKeeper(selectedKeeper.id);
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#80603A]/50 pb-6">
        <div className="flex items-center gap-4">
          <ArchivalLanternIcon size={44} />
          <div>
            <WaxSealBadge label={`03 · ${t.prodMemoryBridge}`} tone="terracotta" />
            <h1 className="font-display text-4xl font-bold mt-1">{t.memoryStudioTitle}</h1>
          </div>
        </div>
      </div>

      {loading && <ArchiveStateBanner kind="loading" message="Loading Knowledge Keepers and legacy interviews..." />}
      {error && <ArchiveStateBanner kind="error" message={error} />}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        <div className="lg:col-span-4 space-y-3">
          <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[#392419]">Knowledge Keepers</h2>
          {keepers.map((k) => (
            <button
              key={k.id}
              onClick={() => selectKeeper(k.id)}
              className={`w-full text-left border p-4 transition-colors ${
                selectedKeeper?.id === k.id ? "border-[#713C37] bg-[#F4E8CE] shadow-parchment" : "border-[#80603A]/50 bg-[#E8D3AA]/60"
              }`}
            >
              <div className="flex justify-between gap-2">
                <WaxSealBadge label={k.legacy_group} tone="terracotta" />
                {k.is_demonstration && <WaxSealBadge label="Demo" tone="bronze" />}
              </div>
              <div className="font-display text-xl font-bold mt-2">{k.display_name}</div>
              <div className="font-sans text-xs text-[#392419]">{k.region} · {k.interview_count} interview(s)</div>
            </button>
          ))}
        </div>

        <div className="lg:col-span-8 space-y-6">
          {selectedKeeper && (
            <>
              <ParchmentCard accent="terracotta" className="space-y-3">
                <div className="flex flex-wrap justify-between gap-2">
                  <WaxSealBadge label={selectedKeeper.legacy_group} tone="terracotta" />
                  <span className="font-sans text-xs text-[#45513A]">
                    Consent: Recording {selectedKeeper.consent?.allow_recording ? "Yes" : "No"} · AI {selectedKeeper.consent?.allow_ai_processing ? "Yes" : "No"}
                  </span>
                </div>
                <h2 className="font-display text-3xl font-bold">{selectedKeeper.display_name}</h2>
                <p className="font-body text-sm text-[#211811]">{selectedKeeper.biography}</p>

                {/* Ask the Knowledge Keeper */}
                <div className="border-t border-[#80603A]/40 pt-4 space-y-3">
                  <h3 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">
                    Ask About This Knowledge Keeper&apos;s Approved Interviews
                  </h3>
                  <form onSubmit={handleAsk} className="flex flex-col sm:flex-row gap-2">
                    <input
                      value={askQuestion}
                      onChange={(e) => setAskQuestion(e.target.value)}
                      placeholder="e.g. What did they explain about Korvai three shuttles or drying silk?"
                      className="flex-1 border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-sm"
                    />
                    <BrassButton type="submit" disabled={asking}>
                      {asking ? "Retrieving..." : "Ask Archive"}
                    </BrassButton>
                  </form>
                  {askResponse && (
                    <div className="border border-[#B28A45] bg-[#E8D3AA]/70 p-4 space-y-2 text-sm">
                      <WaxSealBadge label={askResponse.label} tone={askResponse.answered ? "forest" : "bronze"} />
                      <p className="font-body text-[#211811]">{askResponse.answer}</p>
                      {askResponse.citations?.length > 0 && (
                        <div className="space-y-1 pt-2 border-t border-[#80603A]/40 text-xs">
                          <div className="font-heading uppercase text-[#713C37]">Cited Interview Passages:</div>
                          {askResponse.citations.map((c: any) => (
                            <div key={c.segment_id} className="bg-[#F4E8CE] p-2 border border-[#80603A]/40">
                              <strong>{c.interview_title}</strong> ({Math.round(c.start_sec)}s–{Math.round(c.end_sec)}s): &ldquo;{c.text}&rdquo;
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </ParchmentCard>

              <OrnamentalDivider label="Recorded Oral Histories" />
              {interviews.map((iv) => (
                <ParchmentCard key={iv.id} accent="gold" className="space-y-3">
                  <div className="flex flex-wrap justify-between gap-2">
                    <WaxSealBadge label={`${iv.category} · ${iv.status}`} tone="bronze" />
                    <span className="font-sans text-xs text-[#898071]">{iv.language}</span>
                  </div>
                  <h3 className="font-display text-2xl font-bold">{iv.title}</h3>
                  {iv.ai_summary && (
                    <div className="border-l-2 border-[#B28A45] bg-[#E8D3AA]/50 px-3 py-2 text-xs">
                      {iv.ai_summary}
                    </div>
                  )}
                  <div className="space-y-2">
                    {(iv.segments || []).map((seg: any) => (
                      <div key={seg.id} className="border border-[#80603A]/40 bg-[#F4E8CE] p-3 text-xs space-y-1">
                        <div className="font-heading text-[#713C37]">
                          [{Math.round(seg.start_sec)}s–{Math.round(seg.end_sec)}s] {seg.prompt_question}
                        </div>
                        <p className="font-body text-[#211811]">{seg.response_text}</p>
                      </div>
                    ))}
                  </div>
                </ParchmentCard>
              ))}

              {/* Guided Interview Studio */}
              {user && (
                <ParchmentCard accent="burgundy" className="space-y-4">
                  <h3 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">
                    Guided Interview Studio
                  </h3>
                  {!activeInterview ? (
                    <form onSubmit={handleStartInterview} className="space-y-3 text-xs">
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                        <input
                          required
                          value={ivTitle}
                          onChange={(e) => setIvTitle(e.target.value)}
                          placeholder="Interview Title"
                          className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2"
                        />
                        <select value={ivCategory} onChange={(e) => setIvCategory(e.target.value)} className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2">
                          {taxonomy.categories.map((c) => <option key={c} value={c}>{c}</option>)}
                        </select>
                      </div>
                      <div className="flex flex-wrap gap-4">
                        <label className="flex items-center gap-1.5">
                          <input type="checkbox" checked={allowAI} onChange={(e) => setAllowAI(e.target.checked)} />
                          Consent to AI Transcription/Extraction
                        </label>
                        <label className="flex items-center gap-1.5">
                          <input type="checkbox" checked={allowPublic} onChange={(e) => setAllowPublic(e.target.checked)} />
                          Consent to Public Publication
                        </label>
                      </div>
                      <BrassButton type="submit">Begin Guided Interview</BrassButton>
                    </form>
                  ) : (
                    <div className="space-y-3 text-xs">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <strong className="font-display text-lg">{activeInterview.title}</strong>
                        <div className="flex gap-2">
                          {!recording ? (
                            <BrassButton variant="secondary" onClick={startRecording} className="px-3 py-1 text-[11px]">Record Voice</BrassButton>
                          ) : (
                            <BrassButton variant="walnut" onClick={stopRecording} className="px-3 py-1 text-[11px]">Stop Recording</BrassButton>
                          )}
                          <BrassButton variant="primary" onClick={handleExtract} className="px-3 py-1 text-[11px]">
                            Extract Summary &amp; Save
                          </BrassButton>
                        </div>
                      </div>
                      {recordedAudioUrl && <audio controls src={recordedAudioUrl} className="w-full" />}
                      <form onSubmit={handleAddSegment} className="space-y-2">
                        <input value={promptQ} onChange={(e) => setPromptQ(e.target.value)} className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
                        <textarea required rows={3} value={responseText} onChange={(e) => setResponseText(e.target.value)} placeholder="Type or transcribe elder's answer..." className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
                        <BrassButton type="submit" variant="secondary">Save Segment &amp; Suggest Follow-Up</BrassButton>
                      </form>
                      {followups.length > 0 && (
                        <div className="space-y-1 pt-2">
                          <div className="font-heading uppercase text-[#713C37]">Suggested Follow-Up Questions:</div>
                          {followups.map((f, i) => (
                            <button key={i} type="button" onClick={() => setPromptQ(f)} className="block w-full text-left border border-[#80603A]/40 bg-[#E8D3AA]/50 px-2.5 py-1.5 hover:bg-[#E8D3AA]">
                              {f}
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </ParchmentCard>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}
