"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArchiveStateBanner, BrassButton, ParchmentCard } from "@/components/heritage/Primitives";
import { QuillInkIcon } from "@/components/heritage/EngravedIcons";
import { apiFetch, setStoredTokens } from "@/lib/api";
import { LANGUAGE_OPTIONS } from "@/lib/i18n";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function RegisterPage() {
  const router = useRouter();
  const { refreshUser, t } = useArchive();
  const [displayName, setDisplayName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [preferredLanguage, setPreferredLanguage] = useState("en");
  const [onboardingPath, setOnboardingPath] = useState<"explore" | "contribute">("explore");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<any>("/auth/register", {
        method: "POST",
        skipAuth: true,
        body: JSON.stringify({
          display_name: displayName,
          email,
          password,
          preferred_language: preferredLanguage,
          onboarding_path: onboardingPath,
        }),
      });
      setStoredTokens(res.access_token, res.refresh_token);
      await refreshUser();
      router.push("/onboarding");
    } catch (err: any) {
      setError(err.message || "Registration failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-xl px-4 py-12 sm:px-6">
      <ParchmentCard accent="gold" className="space-y-6">
        <div className="flex items-center gap-3 border-b border-[#80603A]/40 pb-4">
          <QuillInkIcon size={38} />
          <div>
            <p className="font-heading text-xs uppercase tracking-[0.2em] text-[var(--text-accent)]">{t.navAccount}</p>
            <h1 className="font-display text-3xl font-bold">{t.registerTitle}</h1>
          </div>
        </div>

        {error && <ArchiveStateBanner kind="error" message={error} />}

        <form onSubmit={handleRegister} className="space-y-4">
          <div>
            <label htmlFor="reg-name" className="block font-heading text-xs uppercase tracking-wider mb-1">
              {t.registerNameLabel}
            </label>
            <input
              id="reg-name"
              required
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-sm text-[#211811]"
            />
          </div>

          <div>
            <label htmlFor="reg-email" className="block font-heading text-xs uppercase tracking-wider text-[#392419] mb-1">
              Email Address
            </label>
            <input
              id="reg-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-sm text-[#211811]"
            />
          </div>

          <div>
            <label htmlFor="reg-pass" className="block font-heading text-xs uppercase tracking-wider text-[#392419] mb-1">
              Passphrase (minimum 8 characters)
            </label>
            <input
              id="reg-pass"
              type="password"
              minLength={8}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-sm text-[#211811]"
            />
          </div>

          <div>
            <label htmlFor="reg-lang" className="block font-heading text-xs uppercase tracking-wider text-[#392419] mb-1">
              Preferred Language
            </label>
            <select
              id="reg-lang"
              value={preferredLanguage}
              onChange={(e) => setPreferredLanguage(e.target.value)}
              className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-sm text-[#211811]"
            >
              {LANGUAGE_OPTIONS.map((l) => (
                <option key={l.code} value={l.code}>{l.label} ({l.native})</option>
              ))}
            </select>
          </div>

          <div>
            <span className="block font-heading text-xs uppercase tracking-wider text-[#392419] mb-2">
              Choose Your Primary Path
            </span>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => setOnboardingPath("explore")}
                className={`border p-3 text-left ${onboardingPath === "explore" ? "border-[#713C37] bg-[#E8D3AA]" : "border-[#80603A]/50 bg-[#F4E8CE]"}`}
              >
                <div className="font-heading text-xs font-bold uppercase text-[#713C37]">Explore the Archive</div>
                <div className="font-body text-xs text-[#392419] mt-1">Discover traditions, oral histories, skills, and private EchoArchive.</div>
              </button>
              <button
                type="button"
                onClick={() => setOnboardingPath("contribute")}
                className={`border p-3 text-left ${onboardingPath === "contribute" ? "border-[#713C37] bg-[#E8D3AA]" : "border-[#80603A]/50 bg-[#F4E8CE]"}`}
              >
                <div className="font-heading text-xs font-bold uppercase text-[#713C37]">Contribute Knowledge</div>
                <div className="font-body text-xs text-[#392419] mt-1">Document crafts, record elder interviews, and cite historical sites.</div>
              </button>
            </div>
          </div>

          <BrassButton type="submit" disabled={loading} className="w-full">
            {loading ? "Preparing Ledger..." : "Create Account & Continue"}
          </BrassButton>
        </form>

        <p className="text-center font-body text-xs text-[#392419]">
          Already registered?{" "}
          <Link href="/login" className="text-[#713C37] underline font-semibold">Enter the Archive</Link>
        </p>
      </ParchmentCard>
    </div>
  );
}
