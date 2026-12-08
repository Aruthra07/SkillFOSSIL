"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArchiveStateBanner, BrassButton, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { TraditionalLoomToolsIcon } from "@/components/heritage/EngravedIcons";
import { AntiqueLeafletMap } from "@/components/culture/AntiqueLeafletMap";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function SkillFossilPage() {
  const { user, t } = useArchive();
  const [skills, setSkills] = useState<any[]>([]);
  const [practitioners, setPractitioners] = useState<any[]>([]);
  const [radar, setRadar] = useState<any | null>(null);
  const [markers, setMarkers] = useState<any[]>([]);
  const [requests, setRequests] = useState<any[]>([]);
  const [tab, setTab] = useState<"skills" | "practitioners" | "map" | "radar">("skills");
  const [regionFilter, setRegionFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  // Training request modal state
  const [reqTarget, setReqTarget] = useState<{ skillId: string; practitionerId: string; name: string } | null>(null);
  const [reqMsg, setReqMsg] = useState("");
  const [reqType, setReqType] = useState("apprenticeship_inquiry");

  const loadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const q = regionFilter ? `?region=${encodeURIComponent(regionFilter)}` : "";
      const [skRes, prRes, radRes, mapRes] = await Promise.all([
        apiFetch<{ items: any[] }>(`/skills${q}`, { skipAuth: true }),
        apiFetch<{ items: any[] }>(`/skills/practitioners${q}`, { skipAuth: true }),
        apiFetch<any>("/skills/radar", { skipAuth: true }),
        apiFetch<{ markers: any[] }>("/skills/map", { skipAuth: true }),
      ]);
      setSkills(skRes.items || []);
      setPractitioners(prRes.items || []);
      setRadar(radRes);
      setMarkers(
        (mapRes.markers || []).map((m: any) => ({
          id: m.skill_id,
          title: m.name,
          subtitle: `${m.category} · ${m.region}`,
          latitude: m.latitude,
          longitude: m.longitude,
          approximate: true,
        }))
      );
      if (user) {
        const reqs = await apiFetch<{ items: any[] }>("/skills/training/requests");
        setRequests(reqs.items || []);
      }
    } catch (e: any) {
      setError(e.message || "Unable to load SkillFossil records.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [regionFilter, user]);

  const submitTrainingRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!reqTarget) return;
    try {
      await apiFetch("/skills/training/requests", {
        method: "POST",
        body: JSON.stringify({
          skill_id: reqTarget.skillId,
          practitioner_id: reqTarget.practitionerId,
          request_type: reqType,
          message: reqMsg,
        }),
      });
      setStatusMsg(`Training request sent respectfully to ${reqTarget.name}.`);
      setReqTarget(null);
      setReqMsg("");
      await loadAll();
    } catch (e: any) {
      setError(e.message);
    }
  };

  const decideRequest = async (reqId: string, status: "Accepted" | "Declined") => {
    try {
      await apiFetch(`/skills/training/requests/${reqId}`, {
        method: "PUT",
        body: JSON.stringify({ status, practitioner_reply: `Marked ${status} via SkillFossil.` }),
      });
      await loadAll();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#80603A]/50 pb-6">
        <div className="flex items-center gap-4">
          <TraditionalLoomToolsIcon size={44} />
          <div>
            <WaxSealBadge label={`04 · ${t.prodSkillFossil}`} tone="forest" />
            <h1 className="font-display text-4xl font-bold mt-1">{t.secTraditionalSkills}</h1>
          </div>
        </div>
        <input
          value={regionFilter}
          onChange={(e) => setRegionFilter(e.target.value)}
          placeholder="Filter by region..."
          className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-xs"
        />
      </div>

      <div className="flex flex-wrap gap-2">
        {(["skills", "practitioners", "map", "radar"] as const).map((tKey) => (
          <button
            key={tKey}
            onClick={() => setTab(tKey)}
            className={`border px-4 py-2 font-heading text-xs uppercase tracking-[0.14em] ${
              tab === tKey ? "border-[#B28A45] bg-[#392419] text-[#F4E8CE]" : "border-[#80603A] bg-[#F4E8CE]"
            }`}
          >
            {tKey === "skills" && "Skill Taxonomy & Guides"}
            {tKey === "practitioners" && "Practitioners & Apprenticeships"}
            {tKey === "map" && "Skill Discovery Map"}
            {tKey === "radar" && "Skill Disappearance Radar"}
          </button>
        ))}
      </div>

      {statusMsg && <ArchiveStateBanner kind="info" message={statusMsg} />}
      {loading && <ArchiveStateBanner kind="loading" message="Opening workshop folios..." />}
      {error && <ArchiveStateBanner kind="error" message={error} onRetry={loadAll} />}

      {!loading && tab === "skills" && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {skills.map((s) => (
            <ParchmentCard key={s.id} accent="forest" className="space-y-3 flex flex-col justify-between">
              <div className="space-y-2">
                <div className="flex flex-wrap justify-between gap-2">
                  <WaxSealBadge label={s.category} tone="forest" />
                  <WaxSealBadge label={s.documentation_status} tone="bronze" />
                </div>
                <h2 className="font-display text-2xl font-bold">{s.name}</h2>
                <p className="font-sans text-xs text-[#713C37]">{s.region}</p>
                <p className="font-body text-sm text-[#211811]">{s.description}</p>
                <div className="text-xs font-sans text-[#392419]">
                  <strong>Tools:</strong> {(s.tools || []).join(", ")}
                </div>
              </div>
              <div className="pt-2 flex justify-between items-center border-t border-[#80603A]/30">
                <span className="font-sans text-[11px] text-[#898071]">{s.documentation_count} guide(s)</span>
                <Link href={`/skills/${s.id}`} className="font-heading text-xs uppercase text-[#45513A] underline">
                  Inspect Techniques →
                </Link>
              </div>
            </ParchmentCard>
          ))}
        </div>
      )}

      {!loading && tab === "practitioners" && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {practitioners.map((p) => (
              <ParchmentCard key={p.id} accent="gold" className="space-y-3">
                <div className="flex justify-between gap-2">
                  <WaxSealBadge label={p.training_available ? "Open to Learners" : "Archive Profile"} tone={p.training_available ? "forest" : "bronze"} />
                  {p.is_demonstration && <WaxSealBadge label="Demonstration" tone="bronze" />}
                </div>
                <h2 className="font-display text-2xl font-bold">{p.display_name}</h2>
                <p className="font-sans text-xs text-[#713C37]">{p.primary_skill} · {p.region}</p>
                <p className="font-body text-sm">{p.expertise_summary}</p>
                <p className="font-annotation text-xs italic text-[#898071]">Contact policy: {p.contact_channel}</p>
                {user && skills[0] && (
                  <BrassButton
                    variant="secondary"
                    onClick={() => setReqTarget({ skillId: skills[0].id, practitionerId: p.id, name: p.display_name })}
                  >
                    Request Knowledge Transfer
                  </BrassButton>
                )}
              </ParchmentCard>
            ))}
          </div>

          {reqTarget && (
            <ParchmentCard accent="burgundy" className="space-y-3">
              <h3 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">
                Send Permissioned Request to {reqTarget.name}
              </h3>
              <form onSubmit={submitTrainingRequest} className="space-y-3 text-xs">
                <select value={reqType} onChange={(e) => setReqType(e.target.value)} className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2">
                  <option value="apprenticeship_inquiry">Apprenticeship / Guidance Inquiry</option>
                  <option value="workshop">Workshop Participation</option>
                  <option value="institutional_sponsorship">Institutional Documentation Sponsorship</option>
                </select>
                <textarea required rows={3} value={reqMsg} onChange={(e) => setReqMsg(e.target.value)} placeholder="Introduce your learning background or documentation goals..." className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
                <div className="flex gap-2">
                  <BrassButton type="submit">Send Request</BrassButton>
                  <BrassButton type="button" variant="secondary" onClick={() => setReqTarget(null)}>Cancel</BrassButton>
                </div>
              </form>
            </ParchmentCard>
          )}

          {requests.length > 0 && (
            <ParchmentCard accent="forest" className="space-y-3">
              <h3 className="font-heading text-xs uppercase tracking-[0.18em] text-[#45513A]">Your Skill Transfer Requests</h3>
              {requests.map((r) => (
                <div key={r.id} className="flex flex-wrap items-center justify-between gap-2 border-b border-[#80603A]/30 pb-2 text-xs">
                  <div>
                    <span className="font-semibold uppercase">{r.request_type.replace("_", " ")}</span> · Status: <strong>{r.status}</strong>
                    <p className="text-[#392419]">{r.message}</p>
                  </div>
                  {r.status === "Pending" && (
                    <div className="flex gap-2">
                      <BrassButton variant="secondary" onClick={() => decideRequest(r.id, "Accepted")} className="px-2 py-1 text-[11px]">Accept</BrassButton>
                      <BrassButton variant="walnut" onClick={() => decideRequest(r.id, "Declined")} className="px-2 py-1 text-[11px]">Decline</BrassButton>
                    </div>
                  )}
                </div>
              ))}
            </ParchmentCard>
          )}
        </div>
      )}

      {!loading && tab === "map" && <AntiqueLeafletMap markers={markers} />}

      {!loading && tab === "radar" && radar && (
        <div className="space-y-4">
          <ArchiveStateBanner kind="info" message={radar.methodology_note} />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {(radar.items || []).map((item: any) => (
              <ParchmentCard key={item.skill_id} accent={item.has_external_evidence ? "burgundy" : "gold"} className="space-y-2">
                <div className="flex justify-between gap-2">
                  <WaxSealBadge label={item.category} tone="bronze" />
                  <WaxSealBadge label={item.has_external_evidence ? "External Vitality Note" : "Archive Coverage Only"} tone={item.has_external_evidence ? "burgundy" : "forest"} />
                </div>
                <h3 className="font-display text-2xl font-bold">{item.name}</h3>
                <p className="font-sans text-xs text-[#392419]">{item.region}</p>
                <div className="border border-[#80603A]/50 bg-[#E8D3AA]/50 p-3 text-xs space-y-1">
                  <strong>Archive Coverage (Platform Metrics):</strong>
                  <div>Docs: {item.archive_coverage.documentation_entries} · Listed Practitioners: {item.archive_coverage.listed_practitioners} · Open Training: {item.archive_coverage.open_training_listings}</div>
                  {item.archive_coverage.coverage_flags.length > 0 && (
                    <div className="text-[#713C37]">{item.archive_coverage.coverage_flags.join(" · ")}</div>
                  )}
                </div>
                <div className="border-l-2 border-[#713C37] pl-3 text-xs font-body">
                  <strong>Independent Evidence:</strong> {item.independent_decline_evidence}
                </div>
              </ParchmentCard>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
