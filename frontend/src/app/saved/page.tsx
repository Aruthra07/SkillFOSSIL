"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArchiveStateBanner, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function SavedDiscoveriesPage() {
  const { user, t } = useArchive();
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const load = () => {
    if (!user) {
      setLoading(false);
      return;
    }
    apiFetch<{ items: any[] }>("/bookmarks")
      .then((r) => setItems(r.items || []))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, [user]);

  const remove = async (id: string) => {
    await apiFetch(`/bookmarks/${id}`, { method: "DELETE" });
    load();
  };

  return (
    <div className="mx-auto max-w-4xl px-4 py-10 sm:px-6 space-y-6">
      <h1 className="font-display text-4xl font-bold">{t.linkSaved}</h1>
      {!user && <ArchiveStateBanner kind="info" message={t.signInRequired} />}
      {loading && <ArchiveStateBanner kind="loading" message={t.loadingText} />}
      {user && !loading && items.length === 0 && <ArchiveStateBanner kind="empty" message="You have not saved any records yet." />}
      <div className="space-y-3">
        {items.map((b) => (
          <ParchmentCard key={b.id} className="flex items-center justify-between gap-3 py-4">
            <div>
              <WaxSealBadge label={b.module} tone="bronze" />
              <div className="font-display text-xl font-bold mt-1">{b.title}</div>
            </div>
            <div className="flex gap-3 text-xs font-heading uppercase">
              <Link href={`/${b.module === "culture" ? "culture" : b.module}/${b.item_id}`} className="text-[#713C37] underline">Open</Link>
              <button onClick={() => remove(b.id)} className="text-[#898071] hover:text-[#713C37]">Remove</button>
            </div>
          </ParchmentCard>
        ))}
      </div>
    </div>
  );
}
