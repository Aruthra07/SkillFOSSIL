"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { ArchiveStateBanner, BrassButton, ParchmentCard } from "@/components/heritage/Primitives";
import { BrassCompassIcon } from "@/components/heritage/EngravedIcons";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

const INTEREST_OPTIONS = [
  "Handloom and textiles",
  "Traditional crafts",
  "Traditional architecture",
  "Oral traditions",
  "Pottery",
  "Metalworking",
  "Agriculture",
  "Music and instruments",
];

const WORLD_OPTIONS = ["CultureGraph", "EchoArchive", "MemoryBridge", "SkillFossil", "HeritageAR"];

export default function OnboardingPage() {
  const router = useRouter();
  const { user, refreshUser } = useArchive();
  const [interests, setInterests] = useState<string[]>(user?.profile?.interests || []);
  const [categories, setCategories] = useState<string[]>(user?.profile?.preferred_categories || []);
  const [region, setRegion] = useState(user?.profile?.region || "");
  const [bio, setBio] = useState(user?.profile?.bio || "");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const toggle = (list: string[], val: string, setter: (v: string[]) => void) => {
    setter(list.includes(val) ? list.filter((x) => x !== val) : [...list, val]);
  };

  const finishOnboarding = async (skip = false) => {
    setSaving(true);
    setError(null);
    try {
      await apiFetch("/auth/onboarding", {
        method: "PUT",
        body: JSON.stringify(
          skip
            ? { onboarding_completed: true }
            : {
                interests,
                preferred_categories: categories,
                region: region || null,
                bio,
                onboarding_completed: true,
              }
        ),
      });
      await refreshUser();
      router.push("/hall");
    } catch (err: any) {
      setError(err.message || "Unable to save orientation preferences.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
      <ParchmentCard accent="gold" className="space-y-6">
        <div className="flex items-center gap-3 border-b border-[#80603A]/40 pb-4">
          <BrassCompassIcon size={40} />
          <div>
            <p className="font-heading text-xs uppercase tracking-[0.2em] text-[#713C37]">Archival Orientation</p>
            <h1 className="font-display text-3xl font-bold">Personalize Your Discovery Hall</h1>
          </div>
        </div>

        {error && <ArchiveStateBanner kind="error" message={error} />}

        <div className="space-y-4">
          <div>
            <h2 className="font-heading text-xs uppercase tracking-wider text-[#392419] mb-2">
              Areas of Cultural &amp; Craft Interest (Optional)
            </h2>
            <div className="flex flex-wrap gap-2">
              {INTEREST_OPTIONS.map((item) => (
                <button
                  key={item}
                  type="button"
                  onClick={() => toggle(interests, item, setInterests)}
                  className={`border px-3 py-1.5 text-xs font-sans ${
                    interests.includes(item)
                      ? "border-[#713C37] bg-[#713C37] text-[#F4E8CE]"
                      : "border-[#80603A] bg-[#F4E8CE] text-[#211811]"
                  }`}
                >
                  {item}
                </button>
              ))}
            </div>
          </div>

          <div>
            <h2 className="font-heading text-xs uppercase tracking-wider text-[#392419] mb-2">
              Preferred Worlds (Optional)
            </h2>
            <div className="flex flex-wrap gap-2">
              {WORLD_OPTIONS.map((w) => (
                <button
                  key={w}
                  type="button"
                  onClick={() => toggle(categories, w, setCategories)}
                  className={`border px-3 py-1.5 text-xs font-sans ${
                    categories.includes(w)
                      ? "border-[#45513A] bg-[#45513A] text-[#F4E8CE]"
                      : "border-[#80603A] bg-[#F4E8CE] text-[#211811]"
                  }`}
                >
                  {w}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block font-heading text-xs uppercase tracking-wider text-[#392419] mb-1">
                Region of Interest (Optional)
              </label>
              <input
                value={region}
                onChange={(e) => setRegion(e.target.value)}
                placeholder="e.g. Tamil Nadu, Kerala, Andalusia"
                className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label className="block font-heading text-xs uppercase tracking-wider text-[#392419] mb-1">
                Short Researcher / Explorer Note (Optional)
              </label>
              <input
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="Family historian, weaver, architect..."
                className="w-full border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-sm"
              />
            </div>
          </div>
        </div>

        <div className="flex flex-wrap justify-between gap-3 pt-2">
          <BrassButton variant="secondary" onClick={() => finishOnboarding(true)} disabled={saving}>
            Skip Optional Fields
          </BrassButton>
          <BrassButton variant="primary" onClick={() => finishOnboarding(false)} disabled={saving}>
            {saving ? "Saving Orientation..." : "Enter Discovery Hall"}
          </BrassButton>
        </div>
      </ParchmentCard>
    </div>
  );
}
