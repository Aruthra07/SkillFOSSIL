"use client";

import React, { useState } from "react";
import { AttributedImage, BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";
import { RotaryTelephoneSVG } from "./AntiqueIllustrations";

interface DiscoveredItem {
  id: string;
  category_id: string;
  category_label: string;
  name: string;
  region: string;
  location: string;
  description: string;
  interesting_fact: string;
  significance?: string;
  image?: any;
  source?: string;
  source_url?: string;
  related_attractions?: string[];
  related_map_location?: {
    latitude: number;
    longitude: number;
    atlas_href?: string;
    travel_href?: string;
  };
}

export const RotaryAndWheelArcade: React.FC<{ onProgressUpdate?: (p: any) => void }> = ({ onProgressUpdate }) => {
  const { lang, t } = useArchive();
  const [wheelAngle, setWheelAngle] = useState(0);
  const [selectedCategory, setSelectedCategory] = useState<string>("DESTINATION");
  const [lastDialDigit, setLastDialDigit] = useState<number | null>(null);
  const [lastSourceWidget, setLastSourceWidget] = useState<"wheel" | "dial">("wheel");
  const [dialRotation, setDialRotation] = useState(0);
  const [loading, setLoading] = useState(false);
  const [discovery, setDiscovery] = useState<DiscoveredItem | null>(null);
  const [seenIds, setSeenIds] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);

  const wheelSpokes = [
    { category_id: "DESTINATION", label: t.wheelDest, color: "#713C37" },
    { category_id: "CULINARY", label: t.wheelFood, color: "#A65F43" },
    { category_id: "HISTORY_FACT", label: t.wheelFact, color: "#80603A" },
    { category_id: "HIDDEN_SPOT", label: t.wheelHidden, color: "#45513A" },
    { category_id: "GI_CRAFT", label: t.wheelCraft, color: "#5B3624" },
    { category_id: "MONUMENT", label: t.wheelMonument, color: "#68472A" },
    { category_id: "SURPRISE", label: t.wheelSurprise, color: "#392419" },
  ] as const;

  const dialLines = [
    { digit: 1, category_id: "MONUMENT", label: t.dial1 },
    { digit: 2, category_id: "CRAFT", label: t.dial2 },
    { digit: 3, category_id: "CULINARY", label: t.dial3 },
    { digit: 4, category_id: "HIDDEN_GEM", label: t.dial4 },
    { digit: 5, category_id: "MYSTERY", label: t.dial5 },
    { digit: 6, category_id: "EXPEDITION", label: t.dial6 },
    { digit: 7, category_id: "TEMPLE_ART", label: t.dial7 },
  ] as const;

  const fetchDiscovery = async (
    opts: { category_id?: string; dial_digit?: number; widget: "wheel" | "dial" },
    spinReset = false
  ) => {
    setLoading(true);
    setError(null);
    setLastSourceWidget(opts.widget);

    const excludes = spinReset ? [] : seenIds.slice(-8);

    try {
      const res = await apiFetch<{
        discovery: DiscoveredItem;
        requested_category: string;
        resolved_category: string;
        progress?: any;
      }>("/voyage/spin", {
        method: "POST",
        body: JSON.stringify({
          category_id: opts.category_id,
          dial_digit: opts.dial_digit,
          lang,
          exclude_ids: excludes,
        }),
      });

      const item = res.discovery;
      // Strict client-side category verification guard matching backend
      if (
        opts.category_id &&
        opts.category_id !== "SURPRISE" &&
        item.category_id !== opts.category_id &&
        opts.dial_digit === undefined
      ) {
        throw new Error(`Category mismatch: expected ${opts.category_id}, received ${item.category_id}`);
      }

      setDiscovery(item);
      setSeenIds((prev) => Array.from(new Set([...prev.slice(-12), item.id])));
      if (res.progress && onProgressUpdate) onProgressUpdate(res.progress);
    } catch (e: any) {
      setError(e.message || "Could not retrieve verified discovery.");
    } finally {
      setLoading(false);
    }
  };

  const triggerSpin = (category_id: string) => {
    setSelectedCategory(category_id);
    setLastDialDigit(null);
    const segIdx = wheelSpokes.findIndex((s) => s.category_id === category_id);
    const stepDeg = 360 / wheelSpokes.length;
    setWheelAngle((prev) => prev + 720 + (segIdx >= 0 ? segIdx * stepDeg : 90));
    fetchDiscovery({ category_id, widget: "wheel" }, false);
  };

  const triggerRotaryDial = (dialDigit: number, categoryId: string) => {
    setLastDialDigit(dialDigit);
    setSelectedCategory(categoryId);
    setDialRotation(45 + dialDigit * 26);
    setTimeout(() => setDialRotation(0), 620);
    fetchDiscovery({ category_id: categoryId, dial_digit: dialDigit, widget: "dial" }, false);
  };

  const triggerDiscoverAnother = () => {
    if (lastSourceWidget === "dial" && lastDialDigit !== null) {
      const dl = dialLines.find((d) => d.digit === lastDialDigit);
      if (dl) {
        triggerRotaryDial(dl.digit, dl.category_id);
        return;
      }
    }
    triggerSpin(selectedCategory);
  };

  const spokeAngle = 360 / wheelSpokes.length;

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
        {/* 1. 7-Spoke Cartographer's Wheel */}
        <ParchmentCard accent="gold" className="lg:col-span-6 flex flex-col justify-between space-y-4">
          <div className="flex items-center justify-between gap-2">
            <WaxSealBadge label={t.voyageWheelBadge} tone="bronze" showEmblem />
            <span className="font-annotation text-xs italic text-[var(--text-muted)]">7 Categories</span>
          </div>

          <div className="flex flex-col sm:flex-row items-center gap-5">
            <div className="relative shrink-0">
              <div className="absolute -top-2.5 left-1/2 -translate-x-1/2 z-10 w-0 h-0 border-l-[9px] border-r-[9px] border-t-[16px] border-l-transparent border-r-transparent border-t-[var(--accent-burgundy)]" />
              <svg
                width="206"
                height="206"
                viewBox="0 0 200 200"
                style={{ transform: `rotate(${wheelAngle}deg)`, transition: "transform 1.15s cubic-bezier(0.2, 0.85, 0.25, 1)" }}
                aria-label={t.voyageWheelTitle}
              >
                <circle cx="100" cy="100" r="95" fill="#F4E8CE" stroke="#B28A45" strokeWidth="4" />
                {wheelSpokes.map((seg, i) => {
                  const start = (i * spokeAngle - 90) * (Math.PI / 180);
                  const end = ((i + 1) * spokeAngle - 90) * (Math.PI / 180);
                  const x1 = 100 + 88 * Math.cos(start);
                  const y1 = 100 + 88 * Math.sin(start);
                  const x2 = 100 + 88 * Math.cos(end);
                  const y2 = 100 + 88 * Math.sin(end);
                  const mid = ((i * spokeAngle + spokeAngle / 2) - 90) * (Math.PI / 180);
                  const tx = 100 + 56 * Math.cos(mid);
                  const ty = 100 + 56 * Math.sin(mid);
                  return (
                    <g key={seg.category_id} onClick={() => triggerSpin(seg.category_id)} className="cursor-pointer">
                      <path
                        d={`M 100 100 L ${x1} ${y1} A 88 88 0 0 1 ${x2} ${y2} Z`}
                        fill={seg.color}
                        fillOpacity="0.92"
                        stroke="#E8D3AA"
                        strokeWidth="1.5"
                      />
                      <text
                        x={tx}
                        y={ty + 3}
                        fill="#F4E8CE"
                        fontSize="7"
                        fontWeight="bold"
                        textAnchor="middle"
                        transform={`rotate(${i * spokeAngle + spokeAngle / 2}, ${tx}, ${ty})`}
                      >
                        {seg.label.slice(0, 12)}
                      </text>
                    </g>
                  );
                })}
                <circle cx="100" cy="100" r="21" fill="#392419" stroke="#B28A45" strokeWidth="3" />
                <text x="100" y="103" fill="#E8D3AA" fontSize="8" textAnchor="middle" fontWeight="bold">SPIN</text>
              </svg>
            </div>

            <div className="space-y-3 flex-1">
              <h3 className="font-display text-2xl font-bold text-[var(--text-heading)]">{t.voyageWheelTitle}</h3>
              <p className="font-body text-xs text-[var(--text-secondary)]">{t.wheelDesc}</p>
              <div className="flex flex-wrap gap-1.5">
                {wheelSpokes.map((seg) => (
                  <button
                    key={seg.category_id}
                    type="button"
                    disabled={loading}
                    onClick={() => triggerSpin(seg.category_id)}
                    className={`border px-2 py-1 text-[10px] font-heading uppercase tracking-wider transition-colors ${
                      lastSourceWidget === "wheel" && selectedCategory === seg.category_id
                        ? "border-[var(--accent-gold)] bg-[var(--btn-primary-bg)] text-[var(--btn-primary-text)]"
                        : "border-[var(--border-primary)] bg-[var(--surface-elevated)] hover:opacity-85"
                    }`}
                  >
                    {seg.label}
                  </button>
                ))}
              </div>
              <BrassButton type="button" onClick={() => triggerSpin("SURPRISE")} disabled={loading}>
                {loading ? t.spinConsulting : t.voyageSpinBtn}
              </BrassButton>
            </div>
          </div>
        </ParchmentCard>

        {/* 2. Exact 7-Line Rotary Heritage Dial (Dial 1 -> MONUMENT .. Dial 7 -> TEMPLE_ART) */}
        <ParchmentCard accent="burgundy" className="lg:col-span-6 flex flex-col justify-between space-y-4">
          <div className="flex items-center justify-between gap-2">
            <WaxSealBadge label={t.voyageRotaryBadge} tone="burgundy" showEmblem />
            <span className="font-annotation text-xs italic text-[var(--text-muted)]">Dial 1–7</span>
          </div>

          <div className="flex flex-col sm:flex-row items-center gap-5">
            <div className="shrink-0">
              <RotaryTelephoneSVG dialRotation={dialRotation} size={184} />
            </div>
            <div className="space-y-3 flex-1">
              <h3 className="font-display text-2xl font-bold text-[var(--text-heading)]">{t.voyageRotaryTitle}</h3>
              <p className="font-body text-xs text-[var(--text-secondary)]">{t.rotaryDesc}</p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
                {dialLines.map((dl) => (
                  <button
                    key={dl.digit}
                    type="button"
                    disabled={loading}
                    onClick={() => triggerRotaryDial(dl.digit, dl.category_id)}
                    className={`border px-2.5 py-1.5 text-left text-[10px] font-heading uppercase tracking-wider transition-colors ${
                      lastSourceWidget === "dial" && lastDialDigit === dl.digit
                        ? "border-[var(--accent-gold)] bg-[var(--btn-primary-bg)] text-[var(--btn-primary-text)]"
                        : "border-[var(--border-primary)] bg-[var(--surface-elevated)] hover:opacity-85"
                    }`}
                  >
                    {dl.label}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </ParchmentCard>
      </div>

      {/* Revealed Discovery Field Slip */}
      {error && <p className="text-xs text-[var(--text-accent)] font-sans">{error}</p>}
      {discovery && (
        <ParchmentCard accent="forest" className="border-2 border-dashed border-[var(--accent-gold)]">
          <div className="grid grid-cols-1 md:grid-cols-12 gap-5 items-center">
            {discovery.image?.image_url && (
              <div className="md:col-span-4">
                <AttributedImage
                  imageUrl={discovery.image.image_url}
                  sourcePageUrl={discovery.image.source_page_url}
                  creator={discovery.image.creator}
                  license={discovery.image.license}
                  caption={discovery.image.caption}
                  alt={discovery.name}
                  provider={discovery.image.provider}
                />
              </div>
            )}
            <div className={`${discovery.image?.image_url ? "md:col-span-8" : "md:col-span-12"} space-y-3`}>
              <div className="flex flex-wrap items-center justify-between gap-2">
                <WaxSealBadge label={`${discovery.category_label} · ${discovery.category_id}`} tone="forest" showEmblem />
                <span className="font-annotation text-xs italic text-[var(--text-muted)]">
                  {discovery.region || discovery.location}
                </span>
              </div>
              <h4 className="font-display text-3xl font-bold text-[var(--text-heading)]">{discovery.name}</h4>
              <p className="font-body text-sm leading-relaxed text-[var(--text-primary)]">{discovery.description}</p>
              {discovery.interesting_fact && (
                <div className="border-l-2 border-[var(--accent-gold)] pl-3 font-annotation text-xs italic text-[var(--text-secondary)]">
                  {discovery.interesting_fact}
                </div>
              )}
              {discovery.related_attractions && discovery.related_attractions.length > 0 && (
                <div className="text-xs font-sans text-[var(--text-muted)]">
                  <strong>{t.relatedAttractionsLabel}:</strong> {discovery.related_attractions.join(" · ")}
                </div>
              )}
              <div className="flex flex-wrap gap-2.5 pt-1 items-center">
                {discovery.related_map_location?.atlas_href && (
                  <BrassButton href={discovery.related_map_location.atlas_href} variant="primary">
                    {t.navExplore} →
                  </BrassButton>
                )}
                {discovery.related_map_location?.travel_href && (
                  <BrassButton href={discovery.related_map_location.travel_href} variant="secondary">
                    {t.atlasPlanJourney}
                  </BrassButton>
                )}
                <BrassButton type="button" variant="walnut" onClick={triggerDiscoverAnother} disabled={loading}>
                  {loading ? t.spinConsulting : t.discoverAnotherBtn}
                </BrassButton>
              </div>
            </div>
          </div>
        </ParchmentCard>
      )}
    </div>
  );
};
