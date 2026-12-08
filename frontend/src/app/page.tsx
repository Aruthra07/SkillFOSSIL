"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { motion, useReducedMotion } from "framer-motion";
import gsap from "gsap";
import {
  AncientBooksIcon,
  AntiqueTelescopeIcon,
  ArchivalLanternIcon,
  BrassCompassIcon,
  HourglassIcon,
  IlluminatedManuscriptIcon,
  MagnifyingGlassIcon,
  RolledParchmentIcon,
  TempleArchitectureIcon,
  TraditionalLoomToolsIcon,
  VintageCameraIcon,
  WaxSealEmblem,
} from "@/components/heritage/EngravedIcons";
import { AttributedImage, BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { VoyageTrailConnector } from "@/components/voyage/AntiqueIllustrations";
import { ExplorerPassportStrip } from "@/components/voyage/ExplorerPassportStrip";
import { FlipFactCard } from "@/components/voyage/FlipFactCard";
import { RotaryAndWheelArcade } from "@/components/voyage/RotaryAndWheelArcade";
import { TraditionalFoodExplorer } from "@/components/voyage/TraditionalFoodExplorer";
import { TravelCompanionBar } from "@/components/voyage/TravelCompanionBar";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function LandingPage() {
  const prefersReduced = useReducedMotion();
  const { lang, t } = useArchive();
  const heroRef = useRef<HTMLDivElement | null>(null);
  const [exhibitions, setExhibitions] = useState<any[]>([]);
  const [featuredRecord, setFeaturedRecord] = useState<any | null>(null);
  const [samplePlace, setSamplePlace] = useState<any | null>(null);
  const [voyageOverview, setVoyageOverview] = useState<any | null>(null);

  useEffect(() => {
    apiFetch<{ items: any[] }>("/collections?exhibitions_only=true&public_only=true", { skipAuth: true })
      .then((d) => setExhibitions(d.items || []))
      .catch(() => setExhibitions([]));
    apiFetch<any>("/discovery/hall", { skipAuth: true })
      .then((d) => setFeaturedRecord(d.featured_discovery || null))
      .catch(() => setFeaturedRecord(null));
    apiFetch<{ items: any[] }>("/atlas/places", { skipAuth: true })
      .then((d) => {
        const thanj = (d.items || []).find((p) => p.slug === "thanjavur") || (d.items || [])[0];
        setSamplePlace(thanj || null);
      })
      .catch(() => setSamplePlace(null));
  }, []);

  useEffect(() => {
    apiFetch<any>(`/voyage/overview?lang=${lang}`)
      .then((d) => setVoyageOverview(d))
      .catch(() => setVoyageOverview(null));
  }, [lang]);

  useEffect(() => {
    if (prefersReduced || !heroRef.current) return;
    const ctx = gsap.context(() => {
      gsap.from(".ink-mask-reveal", {
        clipPath: "inset(0 100% 0 0)",
        opacity: 0,
        duration: 1.05,
        ease: "power3.out",
      });
      gsap.from(".hero-stagger", {
        y: 14,
        opacity: 0,
        duration: 0.65,
        stagger: 0.12,
        delay: 0.2,
        ease: "power2.out",
      });
      gsap.to(".compass-drift", {
        rotation: 360,
        duration: 120,
        repeat: -1,
        ease: "none",
      });
      gsap.to(".magnifier-glide", {
        x: 9,
        y: -5,
        duration: 4.5,
        repeat: -1,
        yoyo: true,
        ease: "sine.inOut",
      });
    }, heroRef);
    return () => ctx.revert();
  }, [prefersReduced]);

  const heroGalleryImage = samplePlace?.gallery?.[0];
  const treasure = voyageOverview?.todays_treasure;

  return (
    <div ref={heroRef} className="overflow-x-hidden">
      {/* CHAPTER I: Open Two-Page Archival Manuscript Folio */}
      <section className="cartography-surface relative border-b-2 border-[var(--border-primary)] py-10 sm:py-14">
        <svg
          className="pointer-events-none absolute inset-0 h-full w-full opacity-20"
          viewBox="0 0 1200 640"
          fill="none"
          aria-hidden="true"
        >
          <circle cx="960" cy="180" r="190" stroke="#80603A" strokeWidth="1" strokeDasharray="4 6" />
          <circle cx="960" cy="180" r="130" stroke="#B28A45" strokeWidth="1" />
          <path d="M120 480 Q 380 310, 620 390 T 1060 190" stroke="#713C37" strokeWidth="1.8" strokeDasharray="7 5" />
          <circle cx="240" cy="435" r="5" fill="#713C37" />
          <circle cx="620" cy="390" r="5" fill="#713C37" />
          <circle cx="960" cy="180" r="6" fill="#B28A45" stroke="#392419" />
        </svg>

        {!prefersReduced && (
          <motion.div
            initial={{ scaleX: 1 }}
            animate={{ scaleX: 0 }}
            transition={{ duration: 0.85, ease: "easeInOut" }}
            style={{ transformOrigin: "right center" }}
            className="pointer-events-none absolute inset-0 z-10 bg-[var(--nav-bg)]/90"
            aria-hidden="true"
          />
        )}

        <div className="relative mx-auto max-w-7xl px-4 sm:px-6">
          <div className="engraved-border parchment-grain grid grid-cols-1 lg:grid-cols-12 gap-8 p-6 sm:p-10 shadow-ledger">
            <div className="lg:col-span-7 flex flex-col justify-between space-y-5 lg:border-r lg:border-[var(--border-subtle)] lg:pr-8">
              <div className="space-y-4">
                <div className="hero-stagger flex flex-wrap items-center justify-between gap-3">
                  <WaxSealBadge label={t.heroBadge} tone="burgundy" showEmblem />
                  <span className="font-annotation text-xs italic text-[var(--text-muted)]">
                    10°46&apos;58&quot;N · 79°07&apos;54&quot;E · {t.brandSubtitle}
                  </span>
                </div>

                <div className="relative py-1">
                  {t.tagline === "Every Story Deserves to Live Beyond Its Time." ? (
                    <h1 className="ink-mask-reveal font-display text-4xl sm:text-5xl xl:text-[3.35rem] font-bold leading-[1.12] tracking-tight text-[var(--text-heading)]">
                      <span className="italic font-medium text-[var(--text-accent)]">Every Story </span>
                      Deserves to Live{" "}
                      <span className="underline decoration-[var(--accent-gold)] decoration-2 underline-offset-8">
                        Beyond Its Time.
                      </span>
                    </h1>
                  ) : (
                    <h1 className="ink-mask-reveal font-display text-3xl sm:text-4xl xl:text-[2.75rem] font-bold leading-[1.2] tracking-tight text-[var(--text-heading)]">
                      {t.tagline}
                    </h1>
                  )}
                </div>

                <p className="hero-stagger font-body text-base leading-relaxed text-[var(--text-secondary)]">
                  {t.heroSubtitle}
                </p>

                <div className="hero-stagger flex flex-wrap gap-2 text-[11px] font-heading uppercase">
                  <Link href="/atlas" className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] px-2.5 py-1 hover:border-[var(--accent-gold)]">
                    {t.heroChipAtlas}
                  </Link>
                  <Link href="/gi" className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] px-2.5 py-1 hover:border-[var(--accent-gold)]">
                    {t.heroChipGI}
                  </Link>
                  <Link href="/travel" className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] px-2.5 py-1 hover:border-[var(--accent-gold)]">
                    {t.heroChipTravelFood}
                  </Link>
                  <a href="#discovery-arcade" className="border border-[var(--accent-gold)] bg-[var(--surface-card)] px-2.5 py-1 text-[var(--text-accent)]">
                    {t.heroChipDial} ↓
                  </a>
                </div>
              </div>

              <div className="hero-stagger flex flex-wrap items-center gap-3 pt-1">
                <BrassButton href="/atlas" variant="primary">
                  <AntiqueTelescopeIcon size={18} />
                  {t.heroPrimaryCta}
                </BrassButton>
                <BrassButton href="#discovery-arcade" variant="secondary">
                  <BrassCompassIcon size={18} />
                  {t.voyageSpinBtn}
                </BrassButton>
                <BrassButton href="/dispatch" variant="secondary">
                  <AncientBooksIcon size={18} />
                  {t.heroSecondaryCta}
                </BrassButton>
              </div>
            </div>

            <motion.div
              initial={prefersReduced ? false : { opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.75, delay: 0.2 }}
              className="lg:col-span-5 flex flex-col justify-between space-y-4"
            >
              <div className="flex items-center justify-between border-b border-[var(--border-subtle)] pb-2.5">
                <div className="flex items-center gap-3">
                  <div className="compass-drift">
                    <BrassCompassIcon size={36} />
                  </div>
                  <div>
                    <div className="font-heading text-[10px] uppercase tracking-[0.18em] text-[var(--text-accent)]">
                      {t.navCompendium}
                    </div>
                    <div className="font-display text-lg font-bold text-[var(--text-heading)]">
                      {t.heroFolioTitle}
                    </div>
                  </div>
                </div>
                <div className="magnifier-glide">
                  <MagnifyingGlassIcon size={28} />
                </div>
              </div>

              {heroGalleryImage ? (
                <AttributedImage
                  imageUrl={heroGalleryImage.image_url}
                  sourcePageUrl={heroGalleryImage.source_page_url}
                  creator={heroGalleryImage.creator}
                  license={heroGalleryImage.license}
                  caption={heroGalleryImage.caption}
                  alt={heroGalleryImage.caption || "Brihadeeswarar Temple, Thanjavur"}
                  provider={heroGalleryImage.provider}
                />
              ) : (
                <div className="border border-[var(--border-subtle)] bg-[var(--surface-elevated)] p-4">
                  <IlluminatedManuscriptIcon size={40} />
                </div>
              )}

              {featuredRecord && (
                <div className="flex items-center justify-between border-t border-[var(--border-subtle)] pt-2.5 text-xs">
                  <span className="font-annotation italic text-[var(--text-secondary)]">
                    {featuredRecord.name}
                  </span>
                  <Link href={`/culture/${featuredRecord.id}`} className="font-heading uppercase tracking-wider text-[var(--text-accent)] underline">
                    {t.navExplore} →
                  </Link>
                </div>
              )}
            </motion.div>
          </div>
        </div>
      </section>

      {/* CONTINUOUS VOYAGE TRAIL */}
      <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 space-y-2">
        <VoyageTrailConnector label={`I · ${t.voyageCompanionBadge}`} variant="left-to-right" />

        <motion.section
          initial={prefersReduced ? false : { opacity: 0, y: 18 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.15 }}
          transition={{ duration: 0.5 }}
        >
          <TravelCompanionBar modesFromServer={voyageOverview?.travel_modes} />
        </motion.section>

        <VoyageTrailConnector label={`II · ${t.voyageWheelBadge} & ${t.voyageRotaryBadge}`} variant="right-to-left" />

        <motion.section
          id="discovery-arcade"
          initial={prefersReduced ? false : { opacity: 0, y: 18 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true, amount: 0.1 }}
          transition={{ duration: 0.5 }}
          className="space-y-6"
        >
          <RotaryAndWheelArcade
            onProgressUpdate={(prog) =>
              setVoyageOverview((prev: any) => (prev ? { ...prev, progress: prog } : prev))
            }
          />

          {treasure && (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
              <div className="lg:col-span-5">
                <FlipFactCard
                  badge={t.voyageTreasureTitle}
                  frontTitle={`${treasure.hidden_gem_name} (${treasure.place_name})`}
                  frontHint={treasure.hidden_gem_note}
                  backFact={`${treasure.hidden_gem_note} — ${treasure.curiosity_fact}`}
                  image={treasure.image}
                  actionHref={treasure.atlas_href}
                  actionLabel={t.openAtlasBtn}
                  sourceUrl={treasure.source_url}
                />
              </div>

              <ParchmentCard accent="gold" className="lg:col-span-7 flex flex-col justify-between space-y-4">
                <div className="space-y-2">
                  <WaxSealBadge label={t.navCompendium} tone="bronze" />
                  <h3 className="font-display text-3xl font-bold text-[var(--text-heading)]">
                    {t.linkAtlas} · {t.linkGI} · {t.linkTravel}
                  </h3>
                  <p className="font-body text-sm text-[var(--text-secondary)]">
                    {t.descAtlasCard}
                  </p>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
                  <Link href="/atlas" className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] p-3 hover:border-[var(--accent-gold)]">
                    <div className="font-heading uppercase font-bold text-[var(--text-accent)]">{t.linkAtlas}</div>
                    <p className="mt-1 text-[var(--text-secondary)]">{t.atlasAutocompleteHint}</p>
                  </Link>
                  <Link href="/gi" className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] p-3 hover:border-[var(--accent-gold)]">
                    <div className="font-heading uppercase font-bold text-[var(--text-accent)]">{t.linkGI}</div>
                    <p className="mt-1 text-[var(--text-secondary)]">{t.descGICard}</p>
                  </Link>
                  <Link href="/travel" className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] p-3 hover:border-[var(--accent-gold)]">
                    <div className="font-heading uppercase font-bold text-[var(--text-accent)]">{t.linkTravel}</div>
                    <p className="mt-1 text-[var(--text-secondary)]">{t.descTravelCard}</p>
                  </Link>
                </div>
              </ParchmentCard>
            </div>
          )}
        </motion.section>

        <VoyageTrailConnector label={`III · ${t.voyagePassportBadge}`} variant="left-to-right" />

        {voyageOverview?.destinations?.length > 0 && (
          <motion.section
            initial={prefersReduced ? false : { opacity: 0, y: 18 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.1 }}
            transition={{ duration: 0.5 }}
          >
            <ExplorerPassportStrip
              destinations={voyageOverview.destinations}
              badgeCatalog={voyageOverview.badge_catalog || []}
              initialProgress={voyageOverview.progress}
            />
          </motion.section>
        )}

        <VoyageTrailConnector label={`IV · ${t.voyageFoodTitle}`} variant="right-to-left" />

        {/* TRADITIONAL FOOD EXPLORER (With Real Server Pagination / Load More & Tamil/Hindi Support) */}
        <section>
          <TraditionalFoodExplorer />
        </section>

        <VoyageTrailConnector label={`V · ${t.secFiveWorlds} & ${t.secFeaturedExhibitions}`} variant="left-to-right" />

        <section className="space-y-6">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            {[
              { title: t.prodCultureGraph, tag: `01 · ${t.prodCultureGraph}`, href: "/culture", summary: t.descCultureGraph, icon: <BrassCompassIcon size={28} />, tone: "bronze" as const },
              { title: t.prodEchoArchive, tag: `02 · ${t.prodEchoArchive}`, href: "/echo/intro", summary: t.descEchoArchive, icon: <VintageCameraIcon size={28} />, tone: "burgundy" as const },
              { title: t.prodMemoryBridge, tag: `03 · ${t.prodMemoryBridge}`, href: "/memory-bridge/intro", summary: t.descMemoryBridge, icon: <RolledParchmentIcon size={28} />, tone: "terracotta" as const },
              { title: t.prodSkillFossil, tag: `04 · ${t.prodSkillFossil}`, href: "/skills", summary: t.descSkillFossil, icon: <TraditionalLoomToolsIcon size={28} />, tone: "forest" as const },
              { title: t.prodHeritageAR, tag: `05 · ${t.prodHeritageAR}`, href: "/heritage", summary: t.descHeritageAR, icon: <TempleArchitectureIcon size={28} />, tone: "bronze" as const },
            ].map((w) => (
              <ParchmentCard key={w.tag} accent="gold" className="flex flex-col justify-between space-y-3 p-4">
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <WaxSealBadge label={w.tag} tone={w.tone} />
                    {w.icon}
                  </div>
                  <h3 className="font-display text-xl font-bold">{w.title}</h3>
                  <details className="text-xs">
                    <summary className="cursor-pointer font-annotation italic text-[var(--text-accent)]">
                      {t.inspectHighlights}
                    </summary>
                    <p className="mt-1.5 font-body text-[var(--text-secondary)] leading-relaxed">{w.summary}</p>
                  </details>
                </div>
                <BrassButton href={w.href} variant="secondary" className="w-full py-1.5 text-[10px]">
                  {t.navExplore} →
                </BrassButton>
              </ParchmentCard>
            ))}
          </div>

          {exhibitions.length > 0 && (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {exhibitions.map((ex) => (
                <ParchmentCard key={ex.id} accent="burgundy" className="flex flex-col justify-between space-y-3 p-5">
                  <div className="space-y-2">
                    <div className="flex justify-between items-center gap-2">
                      <WaxSealBadge label={t.linkExhibitions} tone="burgundy" showEmblem />
                      <span className="font-annotation text-xs italic text-[var(--text-muted)]">{ex.curator_name}</span>
                    </div>
                    <h3 className="font-display text-2xl font-bold">{ex.title}</h3>
                    <p className="font-body text-xs text-[var(--text-secondary)]">{ex.description}</p>
                  </div>
                  <div className="flex gap-3">
                    <BrassButton href="/exhibitions" variant="secondary" className="py-1.5 text-[11px]">
                      {t.linkExhibitions}
                    </BrassButton>
                    <BrassButton href="/dispatch" variant="primary" className="py-1.5 text-[11px]">
                      {t.linkJournal}
                    </BrassButton>
                  </div>
                </ParchmentCard>
              ))}
            </div>
          )}
        </section>

        <VoyageTrailConnector label={`VI · ${t.secHowItWorks}`} variant="right-to-left" />

        <section className="grid grid-cols-1 lg:grid-cols-12 gap-6 pb-8">
          <ParchmentCard accent="forest" className="lg:col-span-5 space-y-3 p-5">
            <div className="flex items-center gap-2">
              <HourglassIcon size={26} />
              <span className="font-heading text-xs uppercase tracking-[0.18em] text-[var(--text-accent)]">
                {t.secWhyPreservation}
              </span>
            </div>
            <p className="font-body text-sm text-[var(--text-secondary)]">{t.supportingStatement}</p>
            <Link href="/how-it-works" className="inline-block font-heading text-xs uppercase text-[var(--text-accent)] underline">
              {t.linkHowItWorks} →
            </Link>
          </ParchmentCard>

          <div className="lg:col-span-7 border-2 border-[var(--accent-gold)] bg-[var(--nav-bg)] p-6 text-[var(--nav-text)] shadow-ledger flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
            <div className="space-y-1.5">
              <div className="flex items-center gap-2">
                <WaxSealEmblem size={26} />
                <ArchivalLanternIcon size={24} />
                <span className="font-heading text-xs uppercase tracking-[0.18em] text-[var(--accent-gold)]">
                  {t.secContribute}
                </span>
              </div>
              <h2 className="font-display text-2xl font-bold">{t.tagline}</h2>
              <p className="font-annotation text-xs italic text-[var(--nav-muted)]">{t.supportingStatement}</p>
            </div>
            <div className="flex flex-wrap gap-2.5 shrink-0">
              <BrassButton href="/contribute" variant="walnut">{t.secContribute}</BrassButton>
              <BrassButton href="/register" variant="secondary">{t.linkRegister}</BrassButton>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
