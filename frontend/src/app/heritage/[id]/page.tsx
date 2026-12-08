"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { ArchiveStateBanner, AttributedImage, BrassButton, CitationPanel, OrnamentalDivider, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { MonumentViewer3D } from "@/components/heritage-ar/MonumentViewer3D";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export default function HeritageSiteDetailPage() {
  const { t } = useArchive();
  const params = useParams<{ id: string }>();
  const [site, setSite] = useState<any | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeLayerCat, setActiveLayerCat] = useState<string>("All");
  const [speaking, setSpeaking] = useState(false);

  useEffect(() => {
    if (!params?.id) return;
    apiFetch<any>(`/heritage/sites/${params.id}`, { skipAuth: true })
      .then(setSite)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [params?.id]);

  const toggleAudioNarration = () => {
    if (typeof window === "undefined" || !("speechSynthesis" in window) || !site?.audio_narration_text) return;
    if (speaking) {
      window.speechSynthesis.cancel();
      setSpeaking(false);
      return;
    }
    const utt = new SpeechSynthesisUtterance(site.audio_narration_text);
    utt.onend = () => setSpeaking(false);
    setSpeaking(true);
    window.speechSynthesis.speak(utt);
  };

  if (loading) return <div className="mx-auto max-w-5xl p-8"><ArchiveStateBanner kind="loading" message="Opening monument folio..." /></div>;
  if (error || !site) return <div className="mx-auto max-w-5xl p-8"><ArchiveStateBanner kind="error" message={error || "Site unavailable."} /></div>;

  const layers = (site.reconstruction_layers || []).filter(
    (l: any) => activeLayerCat === "All" || l.epistemic_category === activeLayerCat
  );

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 space-y-8">
      <ParchmentCard accent="burgundy" className="space-y-4">
        <div className="flex flex-wrap justify-between gap-2">
          <div className="flex flex-wrap gap-2">
            <WaxSealBadge label={site.site_type} tone="bronze" />
            <WaxSealBadge label={site.verification_status} tone="forest" />
          </div>
          {site.audio_narration_text && (
            <BrassButton variant="secondary" onClick={toggleAudioNarration}>
              {speaking ? "Stop Audio Guide" : "Listen to Audio Guide"}
            </BrassButton>
          )}
        </div>

        <h1 className="font-display text-4xl font-bold">{site.name}</h1>
        <p className="font-sans text-xs uppercase text-[var(--text-accent)]">
          {site.region} · {site.historical_period} ({site.latitude.toFixed(4)}°N, {site.longitude.toFixed(4)}°E)
        </p>
        {site.image && (
          <AttributedImage
            imageUrl={site.image.image_url}
            sourcePageUrl={site.image.source_page_url}
            creator={site.image.creator}
            license={site.image.license}
            caption={site.image.caption}
            alt={site.name}
            provider={site.image.provider}
          />
        )}
        <p className="font-body text-base">{site.documented_history}</p>
        <p className="font-body text-sm text-[var(--text-secondary)]"><strong>{t.atlasTabArchitecture}:</strong> {site.architectural_details}</p>
        <CitationPanel source={site.source} isDemonstration={site.is_demonstration} />
      </ParchmentCard>

      <OrnamentalDivider label="Interactive 3D Architectural Explorer" />
      <MonumentViewer3D
        siteName={site.name}
        preset={site.model_3d_config?.preset}
        annotations={site.model_3d_config?.annotations || []}
      />

      <OrnamentalDivider label="Time Travel Mode — Epistemic Reconstruction Layers" />
      <ParchmentCard accent="gold" className="space-y-4">
        <div className="flex flex-wrap gap-2">
          {[
            "All",
            "Verified historical evidence",
            "Archaeological interpretation",
            "Artistic reconstruction",
            "Uncertain details",
          ].map((cat) => (
            <button
              key={cat}
              onClick={() => setActiveLayerCat(cat)}
              className={`border px-3 py-1.5 text-xs font-sans ${
                activeLayerCat === cat ? "border-[#713C37] bg-[#392419] text-[#F4E8CE]" : "border-[#80603A] bg-[#F4E8CE]"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {layers.map((l: any, i: number) => (
            <div key={i} className="border border-[#80603A]/50 bg-[#E8D3AA]/50 p-4 space-y-1">
              <WaxSealBadge label={l.epistemic_category} tone={l.epistemic_category.includes("Verified") ? "forest" : "bronze"} />
              <h3 className="font-display text-xl font-bold pt-1">{l.layer_name}</h3>
              <p className="font-body text-xs text-[#211811]">{l.description}</p>
            </div>
          ))}
        </div>
      </ParchmentCard>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <ParchmentCard accent="forest" className="space-y-3">
          <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[#45513A]">Documented Inscriptions</h2>
          {(site.inscriptions || []).map((ins: any, i: number) => (
            <div key={i} className="border border-[#80603A]/40 bg-[#F4E8CE] p-3 text-xs space-y-1">
              <div className="font-heading font-bold text-[#713C37]">{ins.title} ({ins.script})</div>
              <p>{ins.summary}</p>
            </div>
          ))}
        </ParchmentCard>

        <ParchmentCard accent="gold" className="space-y-3">
          <h2 className="font-heading text-xs uppercase tracking-[0.18em] text-[#713C37]">AR Companion Architecture</h2>
          <p className="font-body text-xs text-[#211811]">{site.ar_architecture?.honest_notice}</p>
          <ul className="list-disc pl-4 text-xs font-sans text-[#392419] space-y-1">
            {(site.ar_architecture?.supported_targets || []).map((t: string) => <li key={t}>{t}</li>)}
          </ul>
        </ParchmentCard>
      </div>
    </div>
  );
}
