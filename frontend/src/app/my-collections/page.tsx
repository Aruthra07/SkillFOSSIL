"use client";

import React, { useEffect, useState } from "react";
import { ArchiveStateBanner, BrassButton, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { RolledParchmentIcon } from "@/components/heritage/EngravedIcons";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function MyCollectionsPage() {
  const { user, t } = useArchive();
  const [collections, setCollections] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [visibility, setVisibility] = useState("private");

  const load = async () => {
    if (!user) {
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const res = await apiFetch<{ items: any[] }>("/collections");
      setCollections((res.items || []).filter((c) => c.owner_id === user.id || !c.is_exhibition));
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [user]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch("/collections", {
        method: "POST",
        body: JSON.stringify({
          title,
          description,
          is_exhibition: false,
          visibility,
          collection_kind: "personal",
        }),
      });
      setTitle("");
      setDescription("");
      await load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[var(--border-subtle)] pb-6">
        <div className="flex items-center gap-4">
          <RolledParchmentIcon size={44} />
          <div>
            <WaxSealBadge label={t.navPersonal} tone="bronze" />
            <h1 className="font-display text-4xl font-bold mt-1">{t.linkMyCollections}</h1>
          </div>
        </div>
        <BrassButton href="/exhibitions" variant="secondary">{t.linkExhibitions}</BrassButton>
      </div>

      {!user ? (
        <ArchiveStateBanner kind="info" message={t.signInRequired} />
      ) : (
        <>
          {loading && <ArchiveStateBanner kind="loading" message={t.loadingText} />}
          {error && <ArchiveStateBanner kind="error" message={error} />}

          <ParchmentCard accent="gold" className="space-y-3">
            <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[var(--text-accent)]">{t.linkMyCollections}</h2>
            <form onSubmit={handleCreate} className="grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
              <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Collection Title" className="border px-3 py-2 md:col-span-2" />
              <select value={visibility} onChange={(e) => setVisibility(e.target.value)} className="border px-3 py-2">
                <option value="private">Private</option>
                <option value="shared_link">Private Share Link</option>
                <option value="public">Public</option>
              </select>
              <BrassButton type="submit">{t.saveBtn}</BrassButton>
              <textarea value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Personal notes..." className="border px-3 py-2 md:col-span-4" />
            </form>
          </ParchmentCard>

          <OrnamentalDivider label={t.linkMyCollections} />
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {collections.map((c) => (
              <ParchmentCard key={c.id} accent="burgundy" className="space-y-2">
                <div className="flex justify-between">
                  <WaxSealBadge label={c.visibility} tone="forest" />
                </div>
                <h3 className="font-display text-2xl font-bold">{c.title}</h3>
                <p className="font-body text-sm">{c.description}</p>
              </ParchmentCard>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
