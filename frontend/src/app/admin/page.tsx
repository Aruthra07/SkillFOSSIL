"use client";

import React, { useEffect, useState } from "react";
import { ArchiveStateBanner, BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { WaxSealEmblem } from "@/components/heritage/EngravedIcons";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function AdminGovernancePage() {
  const { user, t } = useArchive();
  const [overview, setOverview] = useState<any | null>(null);
  const [contributions, setContributions] = useState<any[]>([]);
  const [corrections, setCorrections] = useState<any[]>([]);
  const [users, setUsers] = useState<any[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [consents, setConsents] = useState<any[]>([]);
  const [sourceMonitor, setSourceMonitor] = useState<any | null>(null);
  const [tab, setTab] = useState<"overview" | "review" | "corrections" | "users" | "consents" | "audit" | "sources">("overview");
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const loadAll = async () => {
    if (!user || (user.role !== "admin" && user.role !== "reviewer")) return;
    setError(null);
    try {
      const [ov, co, cr, au, cn, sm] = await Promise.all([
        apiFetch<any>("/admin/overview"),
        apiFetch<{ items: any[] }>("/admin/contributions"),
        apiFetch<{ items: any[] }>("/admin/corrections"),
        apiFetch<{ items: any[] }>("/admin/audit-logs"),
        apiFetch<{ items: any[] }>("/admin/consents"),
        apiFetch<any>("/admin/sources-monitor"),
      ]);
      setOverview(ov);
      setContributions(co.items || []);
      setCorrections(cr.items || []);
      setAuditLogs(au.items || []);
      setConsents(cn.items || []);
      setSourceMonitor(sm);
      if (user.role === "admin") {
        const us = await apiFetch<{ items: any[] }>("/admin/users");
        setUsers(us.items || []);
      }
    } catch (e: any) {
      setError(e.message);
    }
  };

  useEffect(() => {
    loadAll();
  }, [user]);

  const reviewContribution = async (id: string, status: string) => {
    await apiFetch(`/admin/contributions/${id}/review`, {
      method: "POST",
      body: JSON.stringify({
        status,
        verification_label: status === "Approved" || status === "Published" ? "Verified Record" : "Community Contribution",
        notes: `Editorial decision: ${status}`,
        source_verified: true,
        consent_verified: true,
      }),
    });
    setMsg(`Contribution updated to ${status}.`);
    loadAll();
  };

  const resolveCorrection = async (id: string, status: string) => {
    await apiFetch(`/admin/corrections/${id}`, {
      method: "PUT",
      body: JSON.stringify({ status, reviewer_notes: `Marked ${status} by editorial desk.` }),
    });
    setMsg(`Correction ${status}.`);
    loadAll();
  };

  const changeUserRole = async (userId: string, role: string) => {
    await apiFetch(`/admin/users/${userId}/role`, {
      method: "PUT",
      body: JSON.stringify({ role }),
    });
    setMsg(`Updated user role to ${role}.`);
    loadAll();
  };

  if (!user || (user.role !== "admin" && user.role !== "reviewer")) {
    return (
      <div className="mx-auto max-w-3xl p-8">
        <ArchiveStateBanner kind="error" message="Reviewer or Administrator role required to enter Archive Governance." />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 space-y-8">
      <div className="flex items-center gap-4 border-b border-[#80603A]/50 pb-6">
        <WaxSealEmblem size={44} />
        <div>
          <WaxSealBadge label={`${t.linkAdmin} · ${user.role.toUpperCase()}`} tone="burgundy" />
          <h1 className="font-display text-4xl font-bold mt-1">{t.adminTitle}</h1>
        </div>
      </div>

      {msg && <ArchiveStateBanner kind="info" message={msg} />}
      {error && <ArchiveStateBanner kind="error" message={error} />}

      <div className="flex flex-wrap gap-2">
        {(["overview", "review", "corrections", "sources", "consents", "audit", ...(user.role === "admin" ? ["users"] : [])] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t as any)}
            className={`border px-4 py-2 font-heading text-xs uppercase tracking-wider ${
              tab === t ? "border-[#B28A45] bg-[#392419] text-[#F4E8CE]" : "border-[#80603A] bg-[#F4E8CE]"
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === "overview" && overview && (
        <div className="space-y-6">
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
            {Object.entries(overview.counts).map(([k, v]) => (
              <ParchmentCard key={k} accent="gold" className="p-4">
                <div className="font-heading text-[11px] uppercase text-[#713C37]">{k.replace(/_/g, " ")}</div>
                <div className="font-display text-3xl font-bold mt-1">{String(v)}</div>
              </ParchmentCard>
            ))}
          </div>
          <ParchmentCard accent="forest" className="space-y-2 text-xs">
            <h2 className="font-heading uppercase tracking-wider text-[#45513A]">System &amp; Integration Boundaries</h2>
            <p><strong>AI Service:</strong> {overview.integrations.ai.model} — {overview.integrations.ai.note}</p>
            <p><strong>Graph Engine:</strong> {overview.integrations.graph.provider} · <strong>Vector Index:</strong> {overview.integrations.vector.provider} · <strong>Storage:</strong> {overview.integrations.storage.provider}</p>
          </ParchmentCard>
        </div>
      )}

      {tab === "review" && (
        <div className="space-y-4">
          {contributions.map((c) => (
            <ParchmentCard key={c.id} accent="burgundy" className="space-y-2">
              <div className="flex flex-wrap justify-between gap-2">
                <WaxSealBadge label={`${c.module} · ${c.status}`} tone="burgundy" />
                <span className="font-sans text-xs text-[#898071]">Attribution: {c.attribution_name}</span>
              </div>
              <h3 className="font-display text-2xl font-bold">{c.title}</h3>
              <p className="font-body text-sm">{c.summary}</p>
              <div className="flex flex-wrap gap-2 pt-2">
                {["Under Review", "Needs Correction", "Approved", "Published", "Archived"].map((st) => (
                  <BrassButton key={st} variant="secondary" onClick={() => reviewContribution(c.id, st)} className="px-3 py-1 text-[11px]">
                    {st}
                  </BrassButton>
                ))}
              </div>
            </ParchmentCard>
          ))}
        </div>
      )}

      {tab === "corrections" && (
        <div className="space-y-3">
          {corrections.map((cr) => (
            <ParchmentCard key={cr.id} className="space-y-2 text-xs">
              <div className="flex justify-between">
                <WaxSealBadge label={`${cr.module} · ${cr.field_name}`} tone="bronze" />
                <WaxSealBadge label={cr.status} tone="forest" />
              </div>
              <p><strong>Proposed:</strong> {cr.proposed_value}</p>
              <p><strong>Reason:</strong> {cr.reason}</p>
              <div className="flex gap-2">
                <BrassButton variant="secondary" onClick={() => resolveCorrection(cr.id, "Accepted")} className="px-3 py-1 text-[11px]">Accept</BrassButton>
                <BrassButton variant="walnut" onClick={() => resolveCorrection(cr.id, "Rejected")} className="px-3 py-1 text-[11px]">Reject</BrassButton>
              </div>
            </ParchmentCard>
          ))}
        </div>
      )}

      {tab === "users" && user.role === "admin" && (
        <ParchmentCard className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-[#80603A] font-heading uppercase text-[#713C37]">
                <th className="py-2">Email</th>
                <th className="py-2">Name</th>
                <th className="py-2">Role</th>
                <th className="py-2">Change Role</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} className="border-b border-[#80603A]/30">
                  <td className="py-2">{u.email}</td>
                  <td className="py-2">{u.display_name}</td>
                  <td className="py-2 font-semibold">{u.role}</td>
                  <td className="py-2">
                    <select
                      value={u.role}
                      onChange={(e) => changeUserRole(u.id, e.target.value)}
                      className="border border-[#80603A] bg-[#F4E8CE] px-2 py-1"
                    >
                      {["visitor", "explorer", "contributor", "knowledge_keeper", "researcher", "reviewer", "admin"].map((r) => (
                        <option key={r} value={r}>{r}</option>
                      ))}
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </ParchmentCard>
      )}

      {tab === "consents" && (
        <div className="space-y-2">
          {consents.map((cn) => (
            <ParchmentCard key={cn.id} className="py-3 text-xs flex justify-between items-center">
              <div>
                <strong>{cn.subject_type}</strong> ({cn.subject_id}) · Recording: {String(cn.allow_recording)} · AI: {String(cn.allow_ai_processing)} · Public: {String(cn.allow_public_publication)}
              </div>
              <WaxSealBadge label={cn.withdrawn_at ? "Withdrawn" : "Active"} tone={cn.withdrawn_at ? "burgundy" : "forest"} />
            </ParchmentCard>
          ))}
        </div>
      )}

      {tab === "audit" && (
        <ParchmentCard className="space-y-2 text-xs">
          {auditLogs.map((a) => (
            <div key={a.id} className="border-b border-[#80603A]/30 pb-2 flex justify-between gap-2">
              <div>
                <span className="font-heading font-bold text-[#713C37]">{a.action}</span> — {a.summary}
              </div>
              <span className="text-[#898071]">{new Date(a.created_at).toLocaleString()}</span>
            </div>
          ))}
        </ParchmentCard>
      )}

      {tab === "sources" && sourceMonitor && (
        <div className="space-y-6 text-xs">
          <ParchmentCard accent="forest" className="space-y-2">
            <h2 className="font-heading uppercase tracking-wider text-[#45513A]">External Data Provenance Registry</h2>
            {(sourceMonitor.provenance_registry || []).map((p: any) => (
              <div key={p.id} className="border-b border-[#80603A]/30 pb-2 flex flex-wrap justify-between gap-2">
                <div>
                  <strong>{p.source_name}</strong> ({p.source_category}) · License: {p.license_name}
                  {p.last_error && <div className="text-[#713C37]">Last error: {p.last_error}</div>}
                </div>
                <WaxSealBadge label={p.reliability_status} tone={p.reliability_status === "Active" ? "forest" : "burgundy"} />
              </div>
            ))}
          </ParchmentCard>

          <ParchmentCard accent="gold" className="space-y-2">
            <h2 className="font-heading uppercase tracking-wider text-[#713C37]">Recent Sync &amp; Ingestion Logs</h2>
            {(sourceMonitor.recent_sync_logs || []).map((l: any) => (
              <div key={l.id} className="border-b border-[#80603A]/30 pb-1 flex justify-between gap-2">
                <span><strong>{l.source_name}</strong> [{l.sync_type}] — {l.message}</span>
                <WaxSealBadge label={l.status} tone={l.status === "success" ? "forest" : "burgundy"} />
              </div>
            ))}
          </ParchmentCard>
        </div>
      )}
    </div>
  );
}
