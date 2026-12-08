"use client";

import React from "react";
import { BrassButton, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { ArchivalLanternIcon } from "@/components/heritage/EngravedIcons";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function MemoryBridgeIntroPage() {
  const { t } = useArchive();
  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 space-y-8">
      <div className="flex items-center gap-4">
        <ArchivalLanternIcon size={48} />
        <div>
          <WaxSealBadge label={`03 · ${t.prodMemoryBridge}`} tone="terracotta" />
          <h1 className="font-display text-4xl font-bold mt-1">{t.secListenKeepers}</h1>
        </div>
      </div>

      <ParchmentCard accent="terracotta" className="space-y-4">
        <p className="font-body text-base leading-relaxed">{t.descMemoryBridge}</p>
        <OrnamentalDivider label={t.hiwStep1Title} />
        <p className="font-body text-sm text-[var(--text-secondary)]">{t.hiwStep1Body}</p>
        <div className="flex flex-wrap gap-3 pt-2">
          <BrassButton href="/memory-bridge" variant="primary">{t.linkMemoryBridge}</BrassButton>
          <BrassButton href="/discover" variant="secondary">{t.linkSharedDiscoveries}</BrassButton>
        </div>
      </ParchmentCard>
    </div>
  );
}
