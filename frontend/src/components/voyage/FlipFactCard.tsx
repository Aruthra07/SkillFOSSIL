"use client";

import React, { useState } from "react";
import Link from "next/link";
import { AttributedImage, WaxSealBadge } from "@/components/heritage/Primitives";
import { useArchive } from "@/components/layout/ArchiveProvider";

interface FlipFactCardProps {
  badge: string;
  frontTitle: string;
  frontHint: string;
  backFact: string;
  image?: {
    image_url?: string;
    source_page_url?: string;
    creator?: string;
    license?: string;
    caption?: string;
    provider?: string;
  } | null;
  actionHref?: string;
  actionLabel?: string;
  sourceUrl?: string;
}

export const FlipFactCard: React.FC<FlipFactCardProps> = ({
  badge,
  frontTitle,
  frontHint,
  backFact,
  image,
  actionHref,
  actionLabel,
  sourceUrl,
}) => {
  const { t } = useArchive();
  const [flipped, setFlipped] = useState(false);

  return (
    <div className="border border-[var(--border-primary)] bg-[var(--surface-card)] p-4 shadow-parchment space-y-3">
      <div className="flex items-center justify-between gap-2">
        <WaxSealBadge label={badge} tone={flipped ? "forest" : "burgundy"} />
        <button
          type="button"
          onClick={() => setFlipped((f) => !f)}
          className="border border-[var(--accent-gold)] bg-[var(--surface-elevated)] px-2.5 py-1 font-heading text-[10px] uppercase tracking-wider text-[var(--text-accent)] hover:opacity-85"
        >
          {flipped ? t.showClueCard : t.flipToReveal}
        </button>
      </div>

      {!flipped ? (
        <div className="space-y-3">
          {image?.image_url && (
            <AttributedImage
              imageUrl={image.image_url}
              sourcePageUrl={image.source_page_url}
              creator={image.creator}
              license={image.license}
              caption={image.caption}
              alt={frontTitle}
              provider={image.provider}
            />
          )}
          <div>
            <h4 className="font-display text-xl font-bold text-[var(--text-heading)]">{frontTitle}</h4>
            <p className="mt-1 font-annotation text-sm italic text-[var(--text-secondary)]">{frontHint}</p>
          </div>
        </div>
      ) : (
        <div className="min-h-[220px] flex flex-col justify-between border border-dashed border-[var(--accent-gold)] bg-[var(--surface-elevated)] p-4 space-y-3">
          <div className="space-y-2">
            <div className="font-heading text-[10px] uppercase tracking-[0.18em] text-[var(--text-accent)]">
              {t.verifiedFieldNote}
            </div>
            <h4 className="font-display text-xl font-bold text-[var(--text-heading)]">{frontTitle}</h4>
            <p className="font-body text-sm leading-relaxed text-[var(--text-primary)]">{backFact}</p>
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-[var(--border-subtle)] pt-3 text-xs">
            {actionHref && actionLabel && (
              <Link href={actionHref} className="font-heading uppercase tracking-wider text-[var(--text-accent)] underline">
                {actionLabel} →
              </Link>
            )}
            {sourceUrl && (
              <a href={sourceUrl} target="_blank" rel="noreferrer" className="font-sans text-[11px] text-[var(--text-muted)] underline">
                {t.sourceRefLabel} ↗
              </a>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
