"use client";

import React from "react";
import { BrassButton, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { VintageCameraIcon } from "@/components/heritage/EngravedIcons";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function EchoIntroPage() {
  const { t } = useArchive();
  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 space-y-8">
      <div className="flex items-center gap-4">
        <VintageCameraIcon size={48} />
        <div>
          <WaxSealBadge label={`02 · ${t.prodEchoArchive}`} tone="burgundy" />
          <h1 className="font-display text-4xl font-bold mt-1">{t.secPreserveMemories}</h1>
        </div>
      </div>

      <ParchmentCard accent="burgundy" className="space-y-4">
        <p className="font-body text-base leading-relaxed">{t.descEchoArchive}</p>
        <OrnamentalDivider label={t.linkPrivacy} />
        <div className="flex flex-wrap gap-3 pt-2">
          <BrassButton href="/echo" variant="primary">{t.linkEcho}</BrassButton>
          <BrassButton href="/register" variant="secondary">{t.linkRegister}</BrassButton>
        </div>
      </ParchmentCard>
    </div>
  );
}
