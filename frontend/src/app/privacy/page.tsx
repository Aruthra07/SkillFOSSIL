"use client";

import React, { useEffect, useState } from "react";
import { ArchiveStateBanner, BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function PrivacySecurityPage() {
  const { user, refreshUser } = useArchive();
  const [consents, setConsents] = useState<any[]>([]);
  const [mfaSetupData, setMfaSetupData] = useState<{ secret: string; provisioning_uri: string } | null>(null);
  const [mfaCode, setMfaCode] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const loadConsents = () => {
    if (!user) return;
    apiFetch<any[]>("/auth/privacy/consents").then(setConsents).catch(() => {});
  };

  useEffect(() => {
    loadConsents();
  }, [user]);

  const startMfa = async () => {
    const res = await apiFetch<any>("/auth/mfa/setup", { method: "POST" });
    setMfaSetupData(res);
  };

  const enableMfa = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr(null);
    try {
      await apiFetch("/auth/mfa/enable", { method: "POST", body: JSON.stringify({ code: mfaCode }) });
      setMsg("Two-factor TOTP authentication enabled.");
      setMfaSetupData(null);
      setMfaCode("");
      await refreshUser();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const withdraw = async (id: string) => {
    await apiFetch(`/auth/privacy/withdraw/${id}`, { method: "POST" });
    setMsg("Consent withdrawn and audit logged.");
    loadConsents();
  };

  if (!user) return <div className="mx-auto max-w-3xl p-8"><ArchiveStateBanner kind="info" message="Sign in to manage privacy & consent controls." /></div>;

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 space-y-6">
      <h1 className="font-display text-4xl font-bold">Privacy, MFA &amp; Consent Governance</h1>
      {msg && <ArchiveStateBanner kind="info" message={msg} />}
      {err && <ArchiveStateBanner kind="error" message={err} />}

      <ParchmentCard accent="burgundy" className="space-y-3">
        <div className="flex justify-between items-center">
          <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">Multi-Factor Authentication (TOTP)</h2>
          <WaxSealBadge label={user.mfa_enabled ? "MFA Enabled" : "MFA Optional"} tone={user.mfa_enabled ? "forest" : "bronze"} />
        </div>
        {!user.mfa_enabled && !mfaSetupData && <BrassButton variant="secondary" onClick={startMfa}>Configure Authenticator App</BrassButton>}
        {mfaSetupData && (
          <form onSubmit={enableMfa} className="space-y-2 text-xs">
            <p className="font-body">Enter this TOTP secret in your authenticator app: <strong className="font-mono">{mfaSetupData.secret}</strong></p>
            <input required value={mfaCode} onChange={(e) => setMfaCode(e.target.value)} placeholder="6-digit code" className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2" />
            <BrassButton type="submit">Verify &amp; Enable MFA</BrassButton>
          </form>
        )}
      </ParchmentCard>

      <ParchmentCard accent="gold" className="space-y-3">
        <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">Your Consent Records</h2>
        {consents.length === 0 ? (
          <p className="font-body text-xs text-[#392419]">No contribution or interview consent records on file yet.</p>
        ) : (
          consents.map((c) => (
            <div key={c.id} className="border border-[#80603A]/50 bg-[#E8D3AA]/40 p-3 text-xs flex flex-wrap justify-between items-center gap-2">
              <div>
                <div className="font-heading font-bold uppercase text-[#713C37]">{c.subject_type}</div>
                <div>Recording: {String(c.allow_recording)} · Transcription: {String(c.allow_transcription)} · AI: {String(c.allow_ai_processing)} · Public: {String(c.allow_public_publication)}</div>
                {c.withdrawn_at && <div className="text-[#713C37] font-semibold">Withdrawn</div>}
              </div>
              {!c.withdrawn_at && (
                <BrassButton variant="walnut" onClick={() => withdraw(c.id)} className="px-3 py-1 text-[11px]">Withdraw Consent</BrassButton>
              )}
            </div>
          ))
        )}
      </ParchmentCard>
    </div>
  );
}
