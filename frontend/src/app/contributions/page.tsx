"use client";

import React, { useEffect, useState } from "react";
import { ArchiveStateBanner, BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function MyContributionsPage() {
  const { user, t } = useArchive();
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!user) {
      setLoading(false);
      return;
    }
    apiFetch<{ items: any[] }>("/contributions")
      .then((r) => setItems(r.items || []))
      .finally(() => setLoading(false));
  }, [user]);

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="font-display text-4xl font-bold">{t.linkContributions}</h1>
        <BrassButton href="/contribute" variant="primary">{t.secContribute}</BrassButton>
      </div>
      {!user && <ArchiveStateBanner kind="info" message={t.signInRequired} />}
      {loading && <ArchiveStateBanner kind="loading" message={t.loadingText} />}
      {user && !loading && items.length === 0 && <ArchiveStateBanner kind="empty" message="No submissions yet." />}
      <div className="space-y-4">
        {items.map((c) => (
          <ParchmentCard key={c.id} accent="gold" className="space-y-2">
            <div className="flex flex-wrap justify-between gap-2">
              <WaxSealBadge label={`${c.module} · ${c.status}`} tone="burgundy" />
              <WaxSealBadge label={c.verification_label} tone="forest" />
            </div>
            <h2 className="font-display text-2xl font-bold">{c.title}</h2>
            <p className="font-body text-sm text-[#392419]">{c.summary}</p>
            <p className="font-annotation text-xs italic text-[#898071]">Attribution: {c.attribution_name}</p>
          </ParchmentCard>
        ))}
      </div>
    </div>
  );
}
