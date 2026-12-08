"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AttributedImage, BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";
import { PocketWatchProgressSVG } from "./AntiqueIllustrations";

interface ExplorerPassportProps {
  destinations: any[];
  badgeCatalog: any[];
  initialProgress?: any;
}

export const ExplorerPassportStrip: React.FC<ExplorerPassportProps> = ({
  destinations,
  badgeCatalog,
  initialProgress,
}) => {
  const { lang, t } = useArchive();
  const [stamps, setStamps] = useState<string[]>([]);
  const [badges, setBadges] = useState<string[]>([]);
  const [activePlaceId, setActivePlaceId] = useState<string>(destinations[0]?.place_id || "");
  const [quizAnswer, setQuizAnswer] = useState<Record<string, { correct: boolean; explanation: string }>>({});
  const [statusNote, setStatusNote] = useState<string | null>(null);

  useEffect(() => {
    if (destinations.length && (!activePlaceId || !destinations.some((d) => d.place_id === activePlaceId))) {
      setActivePlaceId(destinations[0].place_id);
    }
  }, [destinations, activePlaceId]);

  useEffect(() => {
    const dbStamps: string[] = (initialProgress?.collected_stamps || []).map((s: any) => String(s.place_id));
    const dbBadges: string[] = (initialProgress?.earned_badges || []).map((b: any) => String(b.code));
    let localStamps: string[] = [];
    if (typeof window !== "undefined") {
      try {
        localStamps = JSON.parse(localStorage.getItem("archival_stamps") || "[]");
      } catch {
        localStamps = [];
      }
    }
    const mergedStamps = Array.from(new Set<string>([...dbStamps, ...localStamps]));
    setStamps(mergedStamps);
    const computedBadges = new Set<string>(dbBadges);
    if (mergedStamps.length >= 1) computedBadges.add("first_stamp");
    if (mergedStamps.length >= 3) computedBadges.add("three_stamps");
    setBadges(Array.from(computedBadges));
  }, [initialProgress]);

  const handleCollectStamp = async (dest: any) => {
    const updated = Array.from(new Set<string>([...stamps, String(dest.place_id)]));
    setStamps(updated);
    if (typeof window !== "undefined") {
      localStorage.setItem("archival_stamps", JSON.stringify(updated));
    }
    const nextBadges = new Set<string>(badges);
    if (updated.length >= 1) nextBadges.add("first_stamp");
    if (updated.length >= 3) nextBadges.add("three_stamps");
    setBadges(Array.from(nextBadges));
    setStatusNote(`${dest.stamp_title} — ${dest.name}`);

    try {
      const res = await apiFetch<{ progress?: any }>("/voyage/stamp", {
        method: "POST",
        body: JSON.stringify({ place_id: dest.place_id }),
      });
      if (res.progress?.earned_badges) {
        setBadges(res.progress.earned_badges.map((b: any) => String(b.code)));
      }
    } catch {
      // Guest stamp preserved cleanly in localStorage
    }
  };

  const handleAnswerQuiz = async (placeId: string, optionIdx: number) => {
    try {
      const res = await apiFetch<{ correct: boolean; explanation: string; progress?: any }>("/voyage/quiz", {
        method: "POST",
        body: JSON.stringify({ place_id: placeId, selected_index: optionIdx, lang }),
      });
      setQuizAnswer((prev) => ({ ...prev, [placeId]: { correct: res.correct, explanation: res.explanation } }));
      if (res.correct) {
        setBadges((prev) => Array.from(new Set<string>([...prev, "lore_scholar"])));
      }
    } catch {
      setStatusNote(t.retryBtn);
    }
  };

  const activeDest = destinations.find((d) => d.place_id === activePlaceId) || destinations[0];
  const progressPct = destinations.length ? Math.round((stamps.length / destinations.length) * 100) : 0;

  return (
    <ParchmentCard accent="gold" className="space-y-6">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-[var(--border-subtle)] pb-4">
        <div className="flex items-center gap-4">
          <PocketWatchProgressSVG percent={progressPct} size={66} />
          <div>
            <WaxSealBadge label={t.voyagePassportBadge} tone="bronze" showEmblem />
            <h3 className="font-display text-2xl sm:text-3xl font-bold mt-1">{t.voyagePassportTitle}</h3>
            <p className="font-sans text-xs text-[var(--text-secondary)]">
              {stamps.length} / {destinations.length} {t.passportCollectedSuffix} ({progressPct}% {t.passportCharted})
            </p>
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          {badgeCatalog.map((b) => {
            const unlocked = badges.includes(b.code);
            return (
              <div
                key={b.code}
                title={b.description}
                className={`border px-2.5 py-1.5 text-[10px] font-heading uppercase tracking-wider ${
                  unlocked
                    ? "border-[var(--accent-gold)] bg-[#45513A] text-[#F4E8CE]"
                    : "border-dashed border-[var(--border-subtle)] bg-[var(--surface-elevated)] text-[var(--text-muted)] opacity-70"
                }`}
              >
                {unlocked ? "★ " : "○ "}
                {b.title}
              </div>
            );
          })}
        </div>
      </div>

      {statusNote && (
        <div className="border-l-2 border-[var(--accent-gold)] bg-[var(--surface-elevated)] px-3 py-2 font-annotation text-xs italic text-[var(--text-accent)]">
          {statusNote}
        </div>
      )}

      {/* Collectible Perforated Postage Stamp Row */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
        {destinations.map((d) => {
          const collected = stamps.includes(d.place_id);
          const selected = activeDest?.place_id === d.place_id;
          return (
            <button
              key={d.place_id}
              type="button"
              onClick={() => setActivePlaceId(d.place_id)}
              className={`text-left border-2 p-3 transition-all relative ${
                selected
                  ? "border-[var(--accent-burgundy)] bg-[var(--surface-card)] shadow-parchment"
                  : "border-dashed border-[var(--border-primary)] bg-[var(--surface-elevated)] hover:border-[var(--accent-gold)]"
              }`}
            >
              <div className="flex items-center justify-between gap-1 text-[10px] font-heading uppercase">
                <span className={collected ? "text-[var(--accent-forest)] font-bold" : "text-[var(--text-muted)]"}>
                  {collected ? t.stampedStatus : t.unstampedStatus}
                </span>
                <span className="font-mono text-[9px] text-[var(--text-muted)]">{d.stamp_code.split("-")[1] || d.stamp_code}</span>
              </div>
              <div className="font-display text-lg font-bold text-[var(--text-heading)] mt-1">{d.name}</div>
              <div className="font-annotation text-[11px] italic text-[var(--text-accent)] truncate">{d.stamp_title}</div>
            </button>
          );
        })}
      </div>

      {/* Active Destination Stamp & Trivia Panel */}
      {activeDest && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 border-t border-[var(--border-subtle)] pt-4 items-center">
          <div className="lg:col-span-4">
            {activeDest.hero_image && (
              <AttributedImage
                imageUrl={activeDest.hero_image.image_url}
                sourcePageUrl={activeDest.hero_image.source_page_url}
                creator={activeDest.hero_image.creator}
                license={activeDest.hero_image.license}
                caption={activeDest.hero_image.caption}
                alt={activeDest.name}
                provider={activeDest.hero_image.provider}
              />
            )}
          </div>

          <div className="lg:col-span-8 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="font-heading text-[11px] uppercase tracking-widest text-[var(--text-accent)]">
                  {activeDest.stamp_subtitle}
                </div>
                <h4 className="font-display text-2xl font-bold">
                  {activeDest.name} {activeDest.local_name && activeDest.local_name !== activeDest.name ? `(${activeDest.local_name})` : ""}
                </h4>
              </div>
              <div className="flex flex-wrap gap-2">
                <BrassButton type="button" variant={stamps.includes(activeDest.place_id) ? "secondary" : "primary"} onClick={() => handleCollectStamp(activeDest)}>
                  {stamps.includes(activeDest.place_id) ? t.stampDoneBtn : t.collectStampBtn}
                </BrassButton>
                <BrassButton href={`/atlas?place=${activeDest.slug}`} variant="secondary">
                  {t.openAtlasBtn}
                </BrassButton>
              </div>
            </div>

            <div className="border border-[var(--border-subtle)] bg-[var(--surface-elevated)] p-3 text-xs space-y-1">
              <strong className="font-heading uppercase text-[var(--text-accent)]">{t.hiddenGemLabel} — {activeDest.hidden_gem_name}:</strong>
              <p className="font-body text-[var(--text-primary)]">{activeDest.hidden_gem_note}</p>
            </div>

            <div className="border border-[var(--border-primary)] bg-[var(--surface-card)] p-4 space-y-2.5">
              <div className="font-heading text-[10px] uppercase tracking-[0.16em] text-[var(--text-accent)]">
                {t.quizHeader}
              </div>
              <p className="font-body text-sm font-semibold">{activeDest.quiz_question}</p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                {(activeDest.quiz_options || []).map((opt: string, idx: number) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => handleAnswerQuiz(activeDest.place_id, idx)}
                    className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] px-3 py-2 text-left text-xs font-sans hover:border-[var(--accent-gold)]"
                  >
                    {String.fromCharCode(65 + idx)}. {opt}
                  </button>
                ))}
              </div>
              {quizAnswer[activeDest.place_id] && (
                <div
                  className={`border-l-2 p-2 text-xs ${
                    quizAnswer[activeDest.place_id].correct
                      ? "border-[var(--accent-forest)] bg-[var(--surface-elevated)] text-[var(--text-primary)]"
                      : "border-[var(--accent-burgundy)] bg-[var(--surface-elevated)] text-[var(--text-primary)]"
                  }`}
                >
                  <strong>{quizAnswer[activeDest.place_id].correct ? t.quizVerifiedWin : t.quizVerifiedTry}</strong>{" "}
                  {quizAnswer[activeDest.place_id].explanation}{" "}
                  <Link href={`/atlas?place=${activeDest.slug}`} className="underline text-[var(--text-accent)] ml-1">
                    {t.navExplore} →
                  </Link>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </ParchmentCard>
  );
};
