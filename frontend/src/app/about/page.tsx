"use client";

import React from "react";
import { OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { WaxSealEmblem } from "@/components/heritage/EngravedIcons";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function AboutArchivePage() {
  const { t } = useArchive();
  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 space-y-8">
      <div className="flex items-center gap-4">
        <WaxSealEmblem size={48} />
        <div>
          <p className="font-heading text-xs uppercase tracking-[0.2em] text-[var(--text-accent)]">{t.aboutCharterLabel}</p>
          <h1 className="font-display text-4xl font-bold">{t.aboutTitle}</h1>
        </div>
      </div>

      <ParchmentCard accent="burgundy" className="space-y-4">
        <WaxSealBadge label={t.linkAbout} tone="burgundy" showEmblem />
        <p className="font-body text-base leading-relaxed">{t.aboutIntro}</p>
        <OrnamentalDivider label={t.secHowItWorks} />
        <ul className="space-y-3 font-body text-sm text-[var(--text-secondary)] list-disc pl-5">
          <li><strong>{t.hiwStep1Title}:</strong> {t.hiwStep1Body}</li>
          <li><strong>{t.hiwStep2Title}:</strong> {t.hiwStep2Body}</li>
          <li><strong>{t.hiwStep3Title}:</strong> {t.hiwStep3Body}</li>
          <li><strong>{t.hiwStep4Title}:</strong> {t.hiwStep4Body}</li>
        </ul>
      </ParchmentCard>
    </div>
  );
}
