"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArchiveStateBanner, BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { AntiqueKeyIcon } from "@/components/heritage/EngravedIcons";
import { apiFetch, setStoredTokens } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function LoginPage() {
  const router = useRouter();
  const { refreshUser, t } = useArchive();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [mfaCode, setMfaCode] = useState("");
  const [needsMfa, setNeedsMfa] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<any>("/auth/login", {
        method: "POST",
        skipAuth: true,
        body: JSON.stringify({ email, password, mfa_code: mfaCode || undefined }),
      });
      setStoredTokens(res.access_token, res.refresh_token);
      await refreshUser();
      router.push(res.user?.profile?.onboarding_completed ? "/hall" : "/onboarding");
    } catch (err: any) {
      if (err.message?.includes("MFA")) setNeedsMfa(true);
      setError(err.message || "Authentication failed.");
    } finally {
      setLoading(false);
    }
  };

  const fillDemo = (demoEmail: string, demoPass: string) => {
    setEmail(demoEmail);
    setPassword(demoPass);
  };

  return (
    <div className="mx-auto max-w-xl px-4 py-12 sm:px-6">
      <ParchmentCard accent="burgundy" className="space-y-6">
        <div className="flex items-center gap-3 border-b border-[#80603A]/40 pb-4">
          <AntiqueKeyIcon size={38} />
          <div>
            <p className="font-heading text-xs uppercase tracking-[0.2em] text-[var(--text-accent)]">{t.navAccount}</p>
            <h1 className="font-display text-3xl font-bold">{t.loginTitle}</h1>
          </div>
        </div>

        {error && <ArchiveStateBanner kind="error" message={error} />}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="login-email" className="block font-heading text-xs uppercase tracking-wider mb-1">
              {t.loginEmailLabel}
            </label>
            <input
              id="login-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full border px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label htmlFor="login-password" className="block font-heading text-xs uppercase tracking-wider mb-1">
              {t.loginPasswordLabel}
            </label>
            <input
              id="login-password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full border px-3 py-2 text-sm"
            />
          </div>

          {needsMfa && (
            <div>
              <label htmlFor="login-mfa" className="block font-heading text-xs uppercase tracking-wider text-[#713C37] mb-1">
                6-Digit Authenticator (TOTP) Code
              </label>
              <input
                id="login-mfa"
                type="text"
                value={mfaCode}
                onChange={(e) => setMfaCode(e.target.value)}
                placeholder="123456"
                className="w-full border border-[#713C37] bg-[#F4E8CE] px-3 py-2 text-sm text-[#211811]"
              />
            </div>
          )}

          <BrassButton type="submit" disabled={loading} className="w-full">
            {loading ? t.loadingText : t.loginSubmitBtn}
          </BrassButton>
        </form>

        <div className="border-t border-[#80603A]/40 pt-4 space-y-2">
          <div className="flex items-center justify-between">
            <WaxSealBadge label="Local Development Demo Accounts" tone="bronze" />
            <Link href="/register" className="font-heading text-xs uppercase text-[#713C37] underline">
              New Archivist? Register
            </Link>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
            <button type="button" onClick={() => fillDemo("explorer@heritage.example.org", "ArchiveExplorer!2026")} className="border border-[#80603A] bg-[#E8D3AA]/60 px-2.5 py-1.5 text-left hover:bg-[#E8D3AA]">
              <strong>Explorer:</strong> explorer@heritage.example.org
            </button>
            <button type="button" onClick={() => fillDemo("keeper@heritage.example.org", "ArchiveKeeper!2026")} className="border border-[#80603A] bg-[#E8D3AA]/60 px-2.5 py-1.5 text-left hover:bg-[#E8D3AA]">
              <strong>Knowledge Keeper:</strong> keeper@heritage.example.org
            </button>
            <button type="button" onClick={() => fillDemo("reviewer@heritage.example.org", "ArchiveReviewer!2026")} className="border border-[#80603A] bg-[#E8D3AA]/60 px-2.5 py-1.5 text-left hover:bg-[#E8D3AA]">
              <strong>Reviewer:</strong> reviewer@heritage.example.org
            </button>
            <button type="button" onClick={() => fillDemo("admin@heritage.example.org", "ArchiveAdmin!2026")} className="border border-[#80603A] bg-[#E8D3AA]/60 px-2.5 py-1.5 text-left hover:bg-[#E8D3AA]">
              <strong>Administrator:</strong> admin@heritage.example.org
            </button>
          </div>
        </div>
      </ParchmentCard>
    </div>
  );
}
