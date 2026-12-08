"use client";

import React, { useState } from "react";
import { ArchiveStateBanner, BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { apiFetch } from "@/lib/api";
import { LANGUAGE_OPTIONS, SupportedLang } from "@/lib/i18n";
import { ThemeMode, useArchive } from "@/components/layout/ArchiveProvider";

export default function ProfilePage() {
  const { user, refreshUser, lang, setLang, theme, setTheme, t } = useArchive();
  const [displayName, setDisplayName] = useState(user?.profile.display_name || "");
  const [bio, setBio] = useState(user?.profile.bio || "");
  const [region, setRegion] = useState(user?.profile.region || "");
  const [msg, setMsg] = useState<string | null>(null);

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/auth/onboarding", {
      method: "PUT",
      body: JSON.stringify({ display_name: displayName, bio, region, preferred_language: lang, onboarding_completed: true }),
    });
    await refreshUser();
    setMsg("Profile & preferences saved.");
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6 space-y-6">
      <ParchmentCard accent="gold" className="space-y-4">
        <div className="flex justify-between items-center">
          <h1 className="font-display text-3xl font-bold">{t.linkProfile}</h1>
          {user && <WaxSealBadge label={user.role.replace("_", " ")} tone="burgundy" showEmblem />}
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 border-b border-[var(--border-subtle)] pb-4 text-sm">
          <div>
            <label className="block font-heading text-xs uppercase mb-1">Language / மொழி / भाषा</label>
            <select
              value={lang}
              onChange={(e) => setLang(e.target.value as SupportedLang)}
              className="w-full border px-3 py-2"
            >
              {LANGUAGE_OPTIONS.map((l) => (
                <option key={l.code} value={l.code}>{l.label} ({l.native})</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block font-heading text-xs uppercase mb-1">Reading Atmosphere</label>
            <select
              value={theme}
              onChange={(e) => setTheme(e.target.value as ThemeMode)}
              className="w-full border px-3 py-2"
            >
              <option value="daylight">{t.themeDaylight}</option>
              <option value="candlelight">{t.themeCandlelight}</option>
              <option value="night">{t.themeNight}</option>
            </select>
          </div>
        </div>

        {!user ? (
          <ArchiveStateBanner kind="info" message={t.signInRequired} />
        ) : (
          <>
            {msg && <ArchiveStateBanner kind="info" message={msg} />}
            <form onSubmit={save} className="space-y-3 text-sm">
              <div>
                <label className="block font-heading text-xs uppercase mb-1">Display Name</label>
                <input value={displayName} onChange={(e) => setDisplayName(e.target.value)} className="w-full border px-3 py-2" />
              </div>
              <div>
                <label className="block font-heading text-xs uppercase mb-1">Region</label>
                <input value={region} onChange={(e) => setRegion(e.target.value)} className="w-full border px-3 py-2" />
              </div>
              <div>
                <label className="block font-heading text-xs uppercase mb-1">Biography / Research Focus</label>
                <textarea rows={3} value={bio} onChange={(e) => setBio(e.target.value)} className="w-full border px-3 py-2" />
              </div>
              <BrassButton type="submit">{t.saveBtn}</BrassButton>
            </form>
          </>
        )}
      </ParchmentCard>
    </div>
  );
}
