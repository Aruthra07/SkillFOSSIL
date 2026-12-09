"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { MuseumArtifactIcon, WaxSealEmblem } from "./EngravedIcons";
import { normalizeMediaUrl } from "@/lib/api";

export const ParchmentCard: React.FC<{
  children: React.ReactNode;
  className?: string;
  accent?: "gold" | "terracotta" | "forest" | "burgundy";
}> = ({ children, className = "", accent = "gold" }) => {
  const accentBorder = {
    gold: "border-[var(--accent-gold)]",
    terracotta: "border-[var(--accent-terracotta)]",
    forest: "border-[var(--accent-forest)]",
    burgundy: "border-[var(--accent-burgundy)]",
  }[accent];

  return (
    <div
      className={`parchment-grain engraved-border relative border ${accentBorder} p-6 text-[var(--text-primary)] shadow-parchment ${className}`}
    >
      <span className="pointer-events-none absolute left-1.5 top-1.5 h-3 w-3 border-l border-t border-[var(--accent-gold)]" />
      <span className="pointer-events-none absolute right-1.5 top-1.5 h-3 w-3 border-r border-t border-[var(--accent-gold)]" />
      <span className="pointer-events-none absolute bottom-1.5 left-1.5 h-3 w-3 border-b border-l border-[var(--accent-gold)]" />
      <span className="pointer-events-none absolute bottom-1.5 right-1.5 h-3 w-3 border-b border-r border-[var(--accent-gold)]" />
      {children}
    </div>
  );
};

export const OrnamentalDivider: React.FC<{ label?: string; className?: string }> = ({
  label,
  className = "",
}) => (
  <div className={`my-8 flex items-center gap-4 ${className}`}>
    <div className="h-[1px] flex-1 bg-gradient-to-r from-transparent via-[var(--border-primary)] to-[var(--accent-gold)]" />
    <div className="flex items-center gap-2 font-heading text-xs uppercase tracking-[0.22em] text-[var(--text-secondary)]">
      <span className="h-2 w-2 rotate-45 border border-[var(--border-primary)] bg-[var(--accent-gold)]" />
      {label && <span>{label}</span>}
      <span className="h-2 w-2 rotate-45 border border-[var(--border-primary)] bg-[var(--accent-gold)]" />
    </div>
    <div className="h-[1px] flex-1 bg-gradient-to-l from-transparent via-[var(--border-primary)] to-[var(--accent-gold)]" />
  </div>
);

export const WaxSealBadge: React.FC<{
  label: string;
  tone?: "burgundy" | "forest" | "bronze" | "terracotta";
  showEmblem?: boolean;
}> = ({ label, tone = "burgundy", showEmblem = false }) => {
  const toneClass = {
    burgundy: "bg-[#713C37] text-[#F4E8CE] border-[#B28A45]",
    forest: "bg-[#45513A] text-[#F4E8CE] border-[#B28A45]",
    bronze: "bg-[#80603A] text-[#F4E8CE] border-[#E8D3AA]",
    terracotta: "bg-[#A65F43] text-[#F4E8CE] border-[#F4E8CE]",
  }[tone];

  return (
    <span
      className={`inline-flex items-center gap-1.5 border px-2.5 py-0.5 font-sans text-[11px] font-semibold uppercase tracking-[0.12em] shadow-sm ${toneClass}`}
    >
      {showEmblem && <WaxSealEmblem size={14} />}
      {label}
    </span>
  );
};

export const BrassButton: React.FC<
  React.ButtonHTMLAttributes<HTMLButtonElement> & {
    variant?: "primary" | "secondary" | "walnut";
    href?: string;
  }
> = ({ children, variant = "primary", href, className = "", ...props }) => {
  const styles = {
    primary:
      "bg-[var(--btn-primary-bg)] text-[var(--btn-primary-text)] border border-[var(--accent-gold)] hover:opacity-90",
    secondary:
      "bg-[var(--btn-secondary-bg)] text-[var(--btn-secondary-text)] border border-[var(--border-primary)] hover:opacity-90",
    walnut:
      "bg-[#713C37] text-[#F4E8CE] border border-[#B28A45] hover:bg-[#5b2e2a]",
  }[variant];

  const classes = `inline-flex items-center justify-center gap-2 px-5 py-2.5 font-heading text-xs font-semibold uppercase tracking-[0.14em] transition-opacity disabled:opacity-50 text-center ${styles} ${className}`;

  if (href) {
    return (
      <Link href={href} className={classes}>
        {children}
      </Link>
    );
  }
  return (
    <button className={classes} {...props}>
      {children}
    </button>
  );
};

export const AttributedImage: React.FC<{
  imageUrl?: string;
  sourcePageUrl?: string;
  creator?: string;
  license?: string;
  caption?: string;
  alt: string;
  provider?: string;
  className?: string;
}> = ({ imageUrl, sourcePageUrl, creator, license, caption, alt, provider, className = "" }) => {
  const resolvedUrl = normalizeMediaUrl(imageUrl);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    setFailed(false);
  }, [resolvedUrl]);

  if (!resolvedUrl || failed) {
    return (
      <div className={`flex flex-col items-center justify-center border border-[var(--border-primary)] bg-[var(--surface-elevated)] p-6 text-center ${className}`}>
        <MuseumArtifactIcon size={40} />
        <p className="mt-2 font-annotation text-xs italic text-[var(--text-muted)]">
          {caption || "Verified photograph currently unavailable; see cited archival record."}
        </p>
        {sourcePageUrl && (
          <a
            href={sourcePageUrl}
            target="_blank"
            rel="noreferrer"
            className="mt-2 font-sans text-[11px] font-semibold text-[var(--text-accent)] underline"
          >
            Source &amp; Licence ↗
          </a>
        )}
      </div>
    );
  }

  return (
    <figure className={`border border-[var(--border-primary)] bg-[var(--surface-elevated)] p-2 ${className}`}>
      <div className="overflow-hidden border border-[var(--border-subtle)] bg-[#1C140D]">
        <img
          src={resolvedUrl}
          alt={alt}
          loading="lazy"
          referrerPolicy="no-referrer"
          onError={() => setFailed(true)}
          className="h-52 w-full object-cover transition-transform duration-500 hover:scale-[1.02]"
        />
      </div>
      <figcaption className="mt-2 space-y-1 px-1 text-[11px] font-sans text-[var(--text-secondary)]">
        {caption && <div className="font-body text-xs text-[var(--text-primary)]">{caption}</div>}
        <div className="flex flex-wrap items-center justify-between gap-2 text-[var(--text-muted)]">
          <span>
            {creator ? `${creator} · ` : ""}
            {license || "Open Access"}
            {provider ? ` (${provider})` : ""}
          </span>
          {sourcePageUrl && (
            <a
              href={sourcePageUrl}
              target="_blank"
              rel="noreferrer"
              className="text-[var(--text-accent)] underline font-semibold"
            >
              Source &amp; Licence ↗
            </a>
          )}
        </div>
      </figcaption>
    </figure>
  );
};

export const CitationPanel: React.FC<{
  source?: {
    title: string;
    author?: string;
    institution?: string;
    source_type?: string;
    url_or_identifier?: string;
    verification_status?: string;
  } | null;
  isDemonstration?: boolean;
}> = ({ source, isDemonstration }) => (
  <div className="mt-4 border-l-2 border-[var(--accent-gold)] bg-[var(--surface-subtle)] px-4 py-3 text-sm">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <span className="font-heading text-xs uppercase tracking-[0.16em] text-[var(--text-secondary)]">
        Archival Provenance &amp; Source
      </span>
      <div className="flex items-center gap-2">
        {isDemonstration && <WaxSealBadge label="Demonstration Archival Entry" tone="bronze" />}
        {source?.verification_status && <WaxSealBadge label={source.verification_status} tone="forest" />}
      </div>
    </div>
    {source ? (
      <div className="mt-2 space-y-1 font-body text-xs text-[var(--text-primary)]">
        <p className="font-semibold">{source.title}</p>
        <p className="text-[var(--text-secondary)]">
          {source.author ? `${source.author} · ` : ""}
          {source.institution || source.source_type || "Archive Record"}
        </p>
        {source.url_or_identifier && (
          <p className="font-sans text-[11px] text-[var(--text-accent)] break-all">
            Reference: {source.url_or_identifier}
          </p>
        )}
      </div>
    ) : (
      <p className="mt-1 font-annotation text-xs italic text-[var(--text-muted)]">
        No independent external citation linked yet; awaiting editorial source verification.
      </p>
    )}
  </div>
);

export const ArchiveStateBanner: React.FC<{
  kind: "loading" | "error" | "empty" | "info";
  message: string;
  onRetry?: () => void;
}> = ({ kind, message, onRetry }) => {
  const tone = {
    loading: "border-[var(--accent-gold)] bg-[var(--surface-card)] text-[var(--text-secondary)]",
    error: "border-[var(--accent-burgundy)] bg-[var(--accent-burgundy)]/15 text-[var(--text-accent)]",
    empty: "border-[var(--border-primary)] bg-[var(--surface-elevated)] text-[var(--text-secondary)]",
    info: "border-[var(--accent-forest)] bg-[var(--accent-forest)]/15 text-[var(--text-primary)]",
  }[kind];

  return (
    <div className={`border px-4 py-3 text-sm ${tone}`} role="status">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="font-body">{message}</p>
        {onRetry && (
          <BrassButton variant="secondary" onClick={onRetry} className="px-3 py-1.5 text-[11px]">
            Retry
          </BrassButton>
        )}
      </div>
    </div>
  );
};
