"use client";

import React, { useEffect, useState } from "react";
import { ArchiveStateBanner, BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function SettingsPage() {
  const { user } = useArchive();
  const [sessions, setSessions] = useState<any[]>([]);
  const [msg, setMsg] = useState<string | null>(null);

  const loadSessions = () => {
    if (!user) return;
    apiFetch<any[]>("/auth/sessions").then(setSessions).catch(() => {});
  };

  useEffect(() => {
    loadSessions();
  }, [user]);

  const revoke = async (id: string) => {
    await apiFetch(`/auth/sessions/${id}`, { method: "DELETE" });
    setMsg("Session revoked.");
    loadSessions();
  };

  if (!user) return <div className="mx-auto max-w-3xl p-8"><ArchiveStateBanner kind="info" message="Sign in to manage account settings." /></div>;

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 space-y-6">
      <h1 className="font-display text-4xl font-bold">Account Settings &amp; Active Sessions</h1>
      {msg && <ArchiveStateBanner kind="info" message={msg} />}
      <ParchmentCard accent="gold" className="space-y-3">
        <div className="flex justify-between items-center">
          <div>
            <div className="font-heading text-xs uppercase text-[#713C37]">Registered Email</div>
            <div className="font-body text-base">{user.email}</div>
          </div>
          <WaxSealBadge label={user.is_verified ? "Verified" : "Unverified"} tone={user.is_verified ? "forest" : "bronze"} />
        </div>
      </ParchmentCard>

      <ParchmentCard accent="burgundy" className="space-y-3">
        <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">Session Ledger</h2>
        {sessions.map((s) => (
          <div key={s.id} className="flex flex-wrap justify-between items-center gap-2 border-b border-[#80603A]/30 pb-2 text-xs">
            <div>
              <div className="font-semibold">{s.user_agent || "Browser Session"}</div>
              <div className="text-[#898071]">IP: {s.ip_address} · {s.is_revoked ? "Revoked" : "Active"}</div>
            </div>
            {!s.is_revoked && <BrassButton variant="secondary" onClick={() => revoke(s.id)} className="px-3 py-1 text-[11px]">Revoke</BrassButton>}
          </div>
        ))}
      </ParchmentCard>
    </div>
  );
}
