"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArchiveStateBanner, BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function NotificationsPage() {
  const { user, t } = useArchive();
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const load = () => {
    if (!user) {
      setLoading(false);
      return;
    }
    apiFetch<{ items: any[] }>("/notifications")
      .then((r) => setItems(r.items || []))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [user]);

  const markRead = async (id: string) => {
    await apiFetch(`/notifications/${id}/read`, { method: "PUT" });
    load();
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 space-y-6">
      <h1 className="font-display text-4xl font-bold">{t.linkNotifications}</h1>
      {loading && <ArchiveStateBanner kind="loading" message={t.loadingText} />}
      {!loading && items.length === 0 && <ArchiveStateBanner kind="empty" message="No dispatches at this time." />}
      <div className="space-y-3">
        {items.map((n) => (
          <ParchmentCard key={n.id} accent={n.is_read ? "gold" : "burgundy"} className="flex justify-between items-start gap-4">
            <div className="space-y-1">
              <WaxSealBadge label={n.is_read ? "Read" : "Unread"} tone={n.is_read ? "bronze" : "burgundy"} />
              <h2 className="font-display text-xl font-bold">{n.title}</h2>
              <p className="font-body text-sm text-[#392419]">{n.message}</p>
              {n.link_path && <Link href={n.link_path} className="text-xs font-heading uppercase text-[#713C37] underline">Open Link →</Link>}
            </div>
            {!n.is_read && <BrassButton variant="secondary" onClick={() => markRead(n.id)} className="px-3 py-1 text-[11px]">Mark Read</BrassButton>}
          </ParchmentCard>
        ))}
      </div>
    </div>
  );
}
