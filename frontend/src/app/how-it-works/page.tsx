"use client";

import React from "react";
import { BrassButton, OrnamentalDivider, ParchmentCard } from "@/components/heritage/Primitives";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function HowItWorksPage() {
  const { t } = useArchive();
  const steps = [
    { num: "I", title: t.hiwStep1Title, body: t.hiwStep1Body },
    { num: "II", title: t.hiwStep2Title, body: t.hiwStep2Body },
    { num: "III", title: t.hiwStep3Title, body: t.hiwStep3Body },
    { num: "IV", title: t.hiwStep4Title, body: t.hiwStep4Body },
  ];

  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 space-y-8">
      <div>
        <p className="font-heading text-xs uppercase tracking-[0.2em] text-[var(--text-accent)]">{t.navCompendium}</p>
        <h1 className="font-display text-4xl font-bold">{t.linkHowItWorks}</h1>
      </div>
      <OrnamentalDivider label={t.secHowItWorks} />
      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        {steps.map((s) => (
          <ParchmentCard key={s.num} accent="gold" className="space-y-2">
            <span className="font-heading text-xs uppercase tracking-[0.2em] text-[var(--text-accent)]">{s.num}</span>
            <h2 className="font-display text-2xl font-bold">{s.title}</h2>
            <p className="font-body text-sm text-[var(--text-secondary)] leading-relaxed">{s.body}</p>
          </ParchmentCard>
        ))}
      </div>
      <div className="flex gap-3">
        <BrassButton href="/register" variant="primary">{t.linkRegister}</BrassButton>
        <BrassButton href="/discover" variant="secondary">{t.linkSharedDiscoveries}</BrassButton>
      </div>
    </div>
  );
}
