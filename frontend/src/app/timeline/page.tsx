"use client";

import React, { useEffect, useState } from "react";
import { ArchiveStateBanner, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { HourglassIcon } from "@/components/heritage/EngravedIcons";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function UnifiedTimelinePage() {
  const { user, t } = useArchive();
  const [sharedEvents, setSharedEvents] = useState<any[]>([]);
  const [personalEvents, setPersonalEvents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      apiFetch<{ events: any[] }>("/discovery/timeline", { skipAuth: true }),
      user ? apiFetch<{ timeline: any[] }>("/echo/timeline") : Promise.resolve({ timeline: [] }),
    ])
      .then(([s, p]) => {
        setSharedEvents(s.events || []);
        setPersonalEvents(p.timeline || []);
      })
      .finally(() => setLoading(false));
  }, [user]);

  return (
    <div className="mx-auto max-w-5xl px-4 py-10 sm:px-6 space-y-8">
      <div className="flex items-center gap-4 border-b border-[#80603A]/50 pb-6">
        <HourglassIcon size={44} />
        <div>
          <WaxSealBadge label={t.navPersonal} tone="bronze" />
          <h1 className="font-display text-4xl font-bold mt-1">{t.linkTimeline}</h1>
        </div>
      </div>

      {loading && <ArchiveStateBanner kind="loading" message="Ordering historical epochs and memories..." />}

      {user && personalEvents.length > 0 && (
        <>
          <OrnamentalDivider label="Your Private EchoArchive Timeline" />
          <div className="space-y-3">
            {personalEvents.map((e) => (
              <ParchmentCard key={e.id} accent="burgundy" className="py-3 flex justify-between items-center">
                <div>
                  <span className="font-heading text-xs text-[#713C37] uppercase">{e.month} · {e.personal_collection}</span>
                  <div className="font-display text-xl font-bold">{e.title}</div>
                </div>
                <WaxSealBadge label={e.media_kind} tone="bronze" />
              </ParchmentCard>
            ))}
          </div>
        </>
      )}

      <OrnamentalDivider label="Public Cultural, Monument &amp; Oral-History Epochs" />
      <div className="space-y-3">
        {sharedEvents.map((ev, idx) => (
          <ParchmentCard key={idx} accent="gold" className="py-4 flex flex-wrap justify-between items-center gap-3">
            <div>
              <div className="font-heading text-xs uppercase tracking-wider text-[#713C37]">
                {ev.period_label} · Precision: {ev.date_precision}
              </div>
              <div className="font-display text-xl font-bold">{ev.title}</div>
              <div className="font-sans text-xs text-[#392419]">{ev.region}</div>
            </div>
            <WaxSealBadge label={`${ev.module.replace("_", " ")} · ${ev.verification_status}`} tone="forest" />
          </ParchmentCard>
        ))}
      </div>
    </div>
  );
}
