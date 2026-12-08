"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { ArchiveStateBanner, BrassButton, CitationPanel, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { KnowledgeGraphCanvas } from "@/components/culture/KnowledgeGraphCanvas";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function SkillDetailPage() {
  const params = useParams<{ id: string }>();
  const { user, t } = useArchive();
  const [detail, setDetail] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [docTitle, setDocTitle] = useState("");
  const [prepNotes, setPrepNotes] = useState("");
  const [mistakes, setMistakes] = useState("");
  const [safety, setSafety] = useState("");
  const [msg, setMsg] = useState<string | null>(null);

  const load = () => {
    if (!params?.id) return;
    apiFetch<any>(`/skills/${params.id}`, { skipAuth: true })
      .then(setDetail)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [params?.id]);

  const submitDoc = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch(`/skills/${params.id}/documentation`, {
        method: "POST",
        body: JSON.stringify({
          skill_id: params.id,
          title: docTitle,
          preparation_notes: prepNotes,
          common_mistakes: mistakes,
          safety_considerations: safety,
          steps: [{ step_number: 1, title: "Core Preparation", instruction: prepNotes }],
        }),
      });
      setMsg("Documentation guide submitted.");
      setDocTitle("");
      setPrepNotes("");
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  if (loading) return <div className="mx-auto max-w-5xl p-8"><ArchiveStateBanner kind="loading" message={t.loadingText} /></div>;
  if (error || !detail) return <div className="mx-auto max-w-5xl p-8"><ArchiveStateBanner kind="error" message={error || "Skill unavailable."} /></div>;

  const { skill, documentations, graph } = detail;

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 space-y-8">
      <ParchmentCard accent="forest" className="space-y-4">
        <div className="flex flex-wrap gap-2">
          <WaxSealBadge label={skill.category} tone="forest" />
          <WaxSealBadge label={skill.verification_status} tone="bronze" />
        </div>
        <h1 className="font-display text-4xl font-bold">{skill.name}</h1>
        <p className="font-sans text-xs uppercase text-[#713C37]">{skill.region}</p>
        <p className="font-body text-base text-[#211811]">{skill.description}</p>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
          <div className="border border-[#80603A]/50 bg-[#E8D3AA]/50 p-3"><strong>Tools:</strong> {skill.tools.join(", ")}</div>
          <div className="border border-[#80603A]/50 bg-[#E8D3AA]/50 p-3"><strong>Materials:</strong> {skill.materials.join(", ")}</div>
          <div className="border border-[#80603A]/50 bg-[#E8D3AA]/50 p-3"><strong>Techniques:</strong> {skill.techniques.join(", ")}</div>
        </div>
        <CitationPanel source={skill.source} isDemonstration={skill.is_demonstration} />
      </ParchmentCard>

      <OrnamentalDivider label="Step-by-Step Craft Documentation" />
      {documentations.map((d: any) => (
        <ParchmentCard key={d.id} accent="gold" className="space-y-3">
          <div className="flex justify-between">
            <h2 className="font-display text-2xl font-bold">{d.title}</h2>
            <WaxSealBadge label={d.review_status} tone="forest" />
          </div>
          <p className="font-body text-sm"><strong>Preparation:</strong> {d.preparation_notes}</p>
          <div className="space-y-2">
            {(d.steps || []).map((st: any) => (
              <div key={st.step_number} className="border border-[#80603A]/40 bg-[#E8D3AA]/40 p-3 text-xs">
                <strong className="font-heading text-[#713C37]">Step {st.step_number}: {st.title}</strong>
                <p className="mt-1 font-body">{st.instruction}</p>
              </div>
            ))}
          </div>
          {d.common_mistakes && <p className="text-xs"><strong>Common Mistakes:</strong> {d.common_mistakes}</p>}
          {d.safety_considerations && <p className="text-xs"><strong>Safety Considerations:</strong> {d.safety_considerations}</p>}
        </ParchmentCard>
      ))}

      {graph?.nodes?.length > 0 && (
        <>
          <OrnamentalDivider label="Skill Knowledge Graph" />
          <KnowledgeGraphCanvas nodes={graph.nodes} edges={graph.edges} />
        </>
      )}

      {user && (
        <ParchmentCard accent="burgundy" className="space-y-3">
          <h3 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">Skill Documentation Studio</h3>
          {msg && <ArchiveStateBanner kind="info" message={msg} />}
          <form onSubmit={submitDoc} className="space-y-3 text-xs">
            <input required value={docTitle} onChange={(e) => setDocTitle(e.target.value)} placeholder="Guide Title" className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
            <textarea required rows={3} value={prepNotes} onChange={(e) => setPrepNotes(e.target.value)} placeholder="Preparation & step instructions" className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <input value={mistakes} onChange={(e) => setMistakes(e.target.value)} placeholder="Common mistakes to avoid" className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
              <input value={safety} onChange={(e) => setSafety(e.target.value)} placeholder="Safety considerations" className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
            </div>
            <BrassButton type="submit">Add Skill Documentation</BrassButton>
          </form>
        </ParchmentCard>
      )}
    </div>
  );
}
