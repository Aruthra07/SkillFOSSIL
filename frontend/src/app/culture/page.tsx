"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArchiveStateBanner, BrassButton, CitationPanel, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { BrassCompassIcon } from "@/components/heritage/EngravedIcons";
import { KnowledgeGraphCanvas } from "@/components/culture/KnowledgeGraphCanvas";
import { AntiqueLeafletMap } from "@/components/culture/AntiqueLeafletMap";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";
import { CulturalRecordItem, GraphEdgeDTO, GraphNodeDTO } from "@/lib/types";

export default function CultureGraphPage() {
  const { t } = useArchive();
  const [records, setRecords] = useState<CulturalRecordItem[]>([]);
  const [categories, setCategories] = useState<{ name: string; count: number }[]>([]);
  const [nodes, setNodes] = useState<GraphNodeDTO[]>([]);
  const [edges, setEdges] = useState<GraphEdgeDTO[]>([]);
  const [markers, setMarkers] = useState<any[]>([]);
  const [timeline, setTimeline] = useState<any[]>([]);
  const [selectedCategory, setSelectedCategory] = useState("");
  const [regionFilter, setRegionFilter] = useState("");
  const [tab, setTab] = useState<"graph" | "map" | "timeline" | "compare">("graph");
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [compareResult, setCompareResult] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAll = async () => {
    setLoading(true);
    setError(null);
    try {
      const p = new URLSearchParams();
      if (selectedCategory) p.set("category", selectedCategory);
      if (regionFilter) p.set("region", regionFilter);
      const [cats, recs, graph, mapRes, tlRes] = await Promise.all([
        apiFetch<{ categories: any[] }>("/culture/categories", { skipAuth: true }),
        apiFetch<{ items: CulturalRecordItem[] }>(`/culture/records?${p.toString()}`, { skipAuth: true }),
        apiFetch<{ nodes: GraphNodeDTO[]; edges: GraphEdgeDTO[] }>(
          `/culture/graph${regionFilter ? `?region=${encodeURIComponent(regionFilter)}` : ""}`,
          { skipAuth: true }
        ),
        apiFetch<{ markers: any[] }>("/culture/map", { skipAuth: true }),
        apiFetch<{ timeline: any[] }>("/culture/timeline", { skipAuth: true }),
      ]);
      setCategories(cats.categories || []);
      setRecords(recs.items || []);
      setNodes(graph.nodes || []);
      setEdges(graph.edges || []);
      setMarkers(
        (mapRes.markers || []).map((m: any) => ({
          id: m.record_id,
          title: m.name,
          subtitle: `${m.category} · ${m.place_name}`,
          latitude: m.latitude,
          longitude: m.longitude,
          approximate: m.is_approximate_location,
        }))
      );
      setTimeline(tlRes.timeline || []);
    } catch (e: any) {
      setError(e.message || "Failed to load CultureGraph data.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
  }, [selectedCategory, regionFilter]);

  const handleExpandNode = async (nodeId: string) => {
    try {
      const sub = await apiFetch<{ nodes: GraphNodeDTO[]; edges: GraphEdgeDTO[] }>(
        `/culture/graph?center_node_id=${encodeURIComponent(nodeId)}&depth=2`,
        { skipAuth: true }
      );
      if (sub.nodes.length) {
        setNodes(sub.nodes);
        setEdges(sub.edges);
      }
    } catch {
      // keep existing graph view
    }
  };

  const runCompare = async () => {
    if (compareIds.length < 2) return;
    try {
      const res = await apiFetch<any>(`/culture/compare?ids=${compareIds.join(",")}`, { skipAuth: true });
      setCompareResult(res);
    } catch (e: any) {
      setError(e.message);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#80603A]/50 pb-6">
        <div className="flex items-center gap-4">
          <BrassCompassIcon size={44} />
          <div>
            <WaxSealBadge label={`01 · ${t.prodCultureGraph}`} tone="bronze" />
            <h1 className="font-display text-4xl font-bold mt-1">{t.secCulturalConnections}</h1>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <input
            value={regionFilter}
            onChange={(e) => setRegionFilter(e.target.value)}
            placeholder="Filter region..."
            className="border border-[#80603A] bg-[#F4E8CE] px-3 py-2 text-xs"
          />
          <BrassButton variant="secondary" onClick={loadAll}>Reset Graph</BrassButton>
        </div>
      </div>

      {/* Mode Switcher */}
      <div className="flex flex-wrap gap-2">
        {(["graph", "map", "timeline", "compare"] as const).map((tKey) => (
          <button
            key={tKey}
            onClick={() => setTab(tKey)}
            className={`border px-4 py-2 font-heading text-xs uppercase tracking-[0.14em] ${
              tab === tKey
                ? "border-[#B28A45] bg-[#392419] text-[#F4E8CE]"
                : "border-[#80603A] bg-[#F4E8CE] text-[#211811]"
            }`}
          >
            {tKey === "graph" && "Interactive Knowledge Graph"}
            {tKey === "map" && "Cultural Map"}
            {tKey === "timeline" && "Historical Timeline"}
            {tKey === "compare" && "Regional Comparison"}
          </button>
        ))}
      </div>

      {loading && <ArchiveStateBanner kind="loading" message="Mapping cultural relationships and provenance..." />}
      {error && <ArchiveStateBanner kind="error" message={error} onRetry={loadAll} />}

      {!loading && (
        <>
          {tab === "graph" && (
            <div className="space-y-2">
              <p className="font-annotation text-xs italic text-[#392419]">
                Click any node to inspect and expand connected traditions, artisans, materials, and heritage sites. Click an edge to verify relationship provenance.
              </p>
              <KnowledgeGraphCanvas nodes={nodes} edges={edges} onExpandNode={handleExpandNode} />
            </div>
          )}

          {tab === "map" && <AntiqueLeafletMap markers={markers} />}

          {tab === "timeline" && (
            <div className="space-y-3">
              {timeline.map((item) => (
                <ParchmentCard key={item.id} accent="gold" className="flex flex-wrap items-center justify-between gap-3 py-4">
                  <div>
                    <div className="font-heading text-xs uppercase tracking-wider text-[#713C37]">
                      {item.period_label} ({item.date_precision})
                    </div>
                    <div className="font-display text-xl font-bold text-[#211811]">{item.name}</div>
                    <div className="font-sans text-xs text-[#392419]">{item.category} · {item.region}</div>
                  </div>
                  <Link href={`/culture/${item.id}`} className="font-heading text-xs uppercase text-[#713C37] underline">
                    View Record →
                  </Link>
                </ParchmentCard>
              ))}
            </div>
          )}

          {tab === "compare" && (
            <ParchmentCard accent="burgundy" className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <p className="font-body text-sm text-[#211811]">
                  Select 2 to 4 cultural records below to compare materials, techniques, and regional contexts.
                </p>
                <BrassButton onClick={runCompare} disabled={compareIds.length < 2}>
                  Compare Selected ({compareIds.length})
                </BrassButton>
              </div>
              <div className="flex flex-wrap gap-2">
                {records.map((r) => {
                  const selected = compareIds.includes(r.id);
                  return (
                    <button
                      key={r.id}
                      onClick={() =>
                        setCompareIds((prev) =>
                          prev.includes(r.id) ? prev.filter((x) => x !== r.id) : prev.length < 4 ? [...prev, r.id] : prev
                        )
                      }
                      className={`border px-3 py-1.5 text-xs font-sans ${
                        selected ? "border-[#713C37] bg-[#713C37] text-[#F4E8CE]" : "border-[#80603A] bg-[#F4E8CE]"
                      }`}
                    >
                      {r.name}
                    </button>
                  );
                })}
              </div>
              {compareResult && (
                <div className="space-y-4 border-t border-[#80603A]/50 pt-4">
                  <div className="border border-[#B28A45] bg-[#E8D3AA]/60 p-3 text-xs">
                    <strong>Shared Materials:</strong> {compareResult.comparison.shared_materials.join(", ") || "None documented"} <br />
                    <strong>Shared Techniques:</strong> {compareResult.comparison.shared_techniques.join(", ") || "None documented"} <br />
                    <span className="font-annotation italic text-[#713C37]">{compareResult.comparison.epistemic_note}</span>
                  </div>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {compareResult.records.map((rec: CulturalRecordItem) => (
                      <div key={rec.id} className="border border-[#80603A] bg-[#F4E8CE] p-4 space-y-2 text-xs">
                        <h3 className="font-display text-lg font-bold">{rec.name}</h3>
                        <p className="text-[#713C37] font-semibold">{rec.region}</p>
                        <p><strong>Materials:</strong> {rec.materials.join(", ")}</p>
                        <p><strong>Techniques:</strong> {rec.techniques.join(", ")}</p>
                        <p>{rec.historical_context}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </ParchmentCard>
          )}
        </>
      )}

      <OrnamentalDivider label="Cultural Categories &amp; Records" />
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-3 space-y-1">
          <button
            onClick={() => setSelectedCategory("")}
            className={`w-full text-left px-3 py-2 text-xs font-heading uppercase tracking-wider border ${
              selectedCategory === "" ? "border-[#713C37] bg-[#392419] text-[#F4E8CE]" : "border-[#80603A]/50 bg-[#F4E8CE]"
            }`}
          >
            All Categories
          </button>
          {categories.map((c) => (
            <button
              key={c.name}
              onClick={() => setSelectedCategory(c.name)}
              className={`w-full flex justify-between px-3 py-2 text-xs font-sans border ${
                selectedCategory === c.name ? "border-[#713C37] bg-[#392419] text-[#F4E8CE]" : "border-[#80603A]/40 bg-[#F4E8CE]"
              }`}
            >
              <span>{c.name}</span>
              <span className="text-[#B28A45]">{c.count}</span>
            </button>
          ))}
        </div>

        <div className="lg:col-span-9 grid grid-cols-1 md:grid-cols-2 gap-5">
          {records.map((r) => (
            <ParchmentCard key={r.id} accent="gold" className="space-y-3">
              <div className="flex flex-wrap justify-between gap-2">
                <WaxSealBadge label={r.category} tone="bronze" />
                <WaxSealBadge label={r.verification_status} tone="forest" />
              </div>
              <h2 className="font-display text-2xl font-bold">{r.name}</h2>
              <p className="font-sans text-xs text-[#713C37]">{r.region} · Language: {r.language}</p>
              <p className="font-body text-sm text-[#211811]">{r.description}</p>
              <div className="flex flex-wrap gap-1.5">
                {r.materials.map((m) => (
                  <span key={m} className="border border-[#80603A]/60 bg-[#E8D3AA]/70 px-2 py-0.5 text-[11px]">{m}</span>
                ))}
              </div>
              <CitationPanel source={r.source} isDemonstration={r.is_demonstration} />
              <div className="pt-1">
                <Link href={`/culture/${r.id}`} className="font-heading text-xs uppercase tracking-[0.14em] text-[#713C37] underline">
                  Open Full Cultural Record →
                </Link>
              </div>
            </ParchmentCard>
          ))}
        </div>
      </div>
    </div>
  );
}
