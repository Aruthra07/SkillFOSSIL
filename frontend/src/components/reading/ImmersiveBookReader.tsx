"use client";

import React, { useEffect, useMemo, useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { BookOpen, Maximize2, Minimize2, Pause, Play, Square, Volume2 } from "lucide-react";
import { BrassButton, OrnamentalDivider, WaxSealBadge } from "@/components/heritage/Primitives";
import { RolledParchmentIcon } from "@/components/heritage/EngravedIcons";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";

export interface BookReaderProps {
  storyType: string;
  storyId: string;
  title: string;
  subtitle?: string;
  paragraphs: string[];
  sourceCredit?: string;
  sourceUrl?: string;
  onClose?: () => void;
}

export const ImmersiveBookReader: React.FC<BookReaderProps> = ({
  storyType,
  storyId,
  title,
  subtitle,
  paragraphs,
  sourceCredit,
  sourceUrl,
  onClose,
}) => {
  const { t } = useArchive();
  const prefersReduced = useReducedMotion();
  const [coverOpened, setCoverOpened] = useState(false);
  const [pageIndex, setPageIndex] = useState(0);
  const [fontSize, setFontSize] = useState(17);
  const [lineSpacing, setLineSpacing] = useState("1.8");
  const [fullscreen, setFullscreen] = useState(false);

  // Web Speech API state
  const [voices, setVoices] = useState<SpeechSynthesisVoice[]>([]);
  const [selectedVoiceURI, setSelectedVoiceURI] = useState("");
  const [rate, setRate] = useState(1.0);
  const [speaking, setSpeaking] = useState(false);
  const [paused, setPaused] = useState(false);
  const [activeParaIdx, setActiveParaIdx] = useState<number | null>(null);
  const [voiceNotice, setVoiceNotice] = useState<string | null>(null);

  // Group paragraphs cleanly into pages (~2 paragraphs per folio page without breaking paragraphs)
  const pages = useMemo(() => {
    const clean = paragraphs.filter((p) => p && p.trim());
    if (clean.length === 0) return [["No narrative text available for this archival folio."]];
    const grouped: string[][] = [];
    for (let i = 0; i < clean.length; i += 2) {
      grouped.push(clean.slice(i, i + 2));
    }
    return grouped;
  }, [paragraphs]);

  useEffect(() => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      setVoiceNotice("Browser speech synthesis is unavailable on this device.");
      return;
    }
    const loadVoices = () => {
      const list = window.speechSynthesis.getVoices();
      setVoices(list);
      if (list.length && !selectedVoiceURI) {
        setSelectedVoiceURI(list[0].voiceURI);
      }
    };
    loadVoices();
    window.speechSynthesis.onvoiceschanged = loadVoices;
    return () => {
      window.speechSynthesis.cancel();
    };
  }, []);

  const syncProgress = (nextPage: number) => {
    apiFetch("/reading/progress", {
      method: "POST",
      body: JSON.stringify({
        story_type: storyType,
        story_id: storyId,
        title,
        current_page: nextPage + 1,
        total_pages: pages.length,
        font_size: fontSize,
        line_spacing: lineSpacing,
      }),
    }).catch(() => {});
  };

  const goToPage = (idx: number) => {
    const clamped = Math.max(0, Math.min(pages.length - 1, idx));
    setPageIndex(clamped);
    setActiveParaIdx(null);
    syncProgress(clamped);
  };

  const speakParagraphs = (startFromIdx = 0) => {
    if (typeof window === "undefined" || !("speechSynthesis" in window)) {
      setVoiceNotice("Read Aloud is not supported in this browser.");
      return;
    }
    window.speechSynthesis.cancel();
    const currentParas = pages[pageIndex] || [];
    if (!currentParas.length) return;

    const chosenVoice = voices.find((v) => v.voiceURI === selectedVoiceURI) || null;
    let idx = startFromIdx;

    const speakNext = () => {
      if (idx >= currentParas.length) {
        setSpeaking(false);
        setPaused(false);
        setActiveParaIdx(null);
        return;
      }
      setActiveParaIdx(idx);
      const utt = new SpeechSynthesisUtterance(currentParas[idx]);
      if (chosenVoice) utt.voice = chosenVoice;
      utt.rate = rate;
      utt.onend = () => {
        idx += 1;
        speakNext();
      };
      utt.onerror = () => {
        setSpeaking(false);
        setActiveParaIdx(null);
      };
      window.speechSynthesis.speak(utt);
    };

    setSpeaking(true);
    setPaused(false);
    speakNext();
  };

  const currentParas = pages[pageIndex] || [];

  return (
    <div
      className={`${
        fullscreen ? "fixed inset-0 z-50 overflow-y-auto bg-[#211811]/95 p-4 sm:p-8" : "relative"
      }`}
    >
      <div className="mx-auto max-w-4xl border-2 border-[#B28A45] bg-[#F4E8CE] text-[#211811] shadow-ledger">
        {/* Reader Toolbar */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#80603A] bg-[#392419] px-5 py-3 text-[#F4E8CE]">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-[#B28A45]" />
            <span className="font-heading text-xs uppercase tracking-[0.16em]">{t.readerTitle}</span>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <label className="flex items-center gap-1">
              <span>Size</span>
              <input type="range" min={14} max={24} value={fontSize} onChange={(e) => setFontSize(Number(e.target.value))} />
            </label>
            <select
              value={lineSpacing}
              onChange={(e) => setLineSpacing(e.target.value)}
              aria-label="Line spacing"
              className="border border-[#80603A] bg-[#211811] px-2 py-1 text-xs"
            >
              <option value="1.5">Compact</option>
              <option value="1.8">Balanced</option>
              <option value="2.1">Relaxed</option>
            </select>
            <button
              onClick={() => setFullscreen((f) => !f)}
              aria-label="Toggle Fullscreen"
              className="border border-[#80603A] p-1.5 hover:border-[#B28A45]"
            >
              {fullscreen ? <Minimize2 className="h-3.5 w-3.5" /> : <Maximize2 className="h-3.5 w-3.5" />}
            </button>
            {onClose && (
              <BrassButton variant="walnut" onClick={onClose} className="px-3 py-1 text-[11px]">
                {t.readerReturn}
              </BrassButton>
            )}
          </div>
        </div>

        {!coverOpened ? (
          /* Animated Book Cover Opening */
          <motion.div
            initial={prefersReduced ? false : { rotateY: -8, opacity: 0.9 }}
            animate={{ rotateY: 0, opacity: 1 }}
            transition={{ duration: 0.5 }}
            className="bg-[#392419] p-10 sm:p-16 text-center text-[#F4E8CE] space-y-5"
          >
            <RolledParchmentIcon size={48} className="mx-auto" />
            <WaxSealBadge label="Archival Folio Edition" tone="burgundy" showEmblem />
            <h2 className="font-display text-3xl sm:text-5xl font-bold">{title}</h2>
            {subtitle && <p className="font-annotation text-sm italic text-[#E8D3AA]">{subtitle}</p>}
            <p className="font-sans text-xs text-[#B28A45]">{pages.length} Folio Page(s)</p>
            <BrassButton onClick={() => { setCoverOpened(true); syncProgress(0); }} variant="walnut">
              {t.readerOpenBook}
            </BrassButton>
          </motion.div>
        ) : (
          <div className="parchment-grain p-6 sm:p-10 space-y-6">
            {/* Read Aloud Controls */}
            <div className="flex flex-wrap items-center justify-between gap-3 border border-[#80603A]/60 bg-[#E8D3AA]/60 px-4 py-2.5 text-xs">
              <div className="flex flex-wrap items-center gap-2">
                <Volume2 className="h-4 w-4 text-[#713C37]" />
                <span className="font-heading uppercase text-[#713C37]">{t.readerReadAloud}:</span>
                {!speaking ? (
                  <BrassButton variant="secondary" onClick={() => speakParagraphs(0)} className="px-2.5 py-1 text-[11px]">
                    <Play className="h-3 w-3" /> {t.readerPlay}
                  </BrassButton>
                ) : paused ? (
                  <BrassButton
                    variant="secondary"
                    onClick={() => { window.speechSynthesis.resume(); setPaused(false); }}
                    className="px-2.5 py-1 text-[11px]"
                  >
                    <Play className="h-3 w-3" /> {t.readerResume}
                  </BrassButton>
                ) : (
                  <BrassButton
                    variant="secondary"
                    onClick={() => { window.speechSynthesis.pause(); setPaused(true); }}
                    className="px-2.5 py-1 text-[11px]"
                  >
                    <Pause className="h-3 w-3" /> {t.readerPause}
                  </BrassButton>
                )}
                {speaking && (
                  <BrassButton
                    variant="walnut"
                    onClick={() => { window.speechSynthesis.cancel(); setSpeaking(false); setPaused(false); setActiveParaIdx(null); }}
                    className="px-2.5 py-1 text-[11px]"
                  >
                    <Square className="h-3 w-3" /> {t.readerStop}
                  </BrassButton>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <select
                  value={selectedVoiceURI}
                  onChange={(e) => setSelectedVoiceURI(e.target.value)}
                  aria-label="Select Voice"
                  className="max-w-[180px] border border-[#80603A] bg-[#F4E8CE] px-2 py-1 text-[11px]"
                >
                  {voices.length === 0 && <option value="">No browser voices reported</option>}
                  {voices.map((v) => (
                    <option key={v.voiceURI} value={v.voiceURI}>
                      {v.name} ({v.lang})
                    </option>
                  ))}
                </select>
                <label className="flex items-center gap-1">
                  <span>Speed {rate.toFixed(1)}x</span>
                  <input type="range" min={0.7} max={1.5} step={0.1} value={rate} onChange={(e) => setRate(Number(e.target.value))} />
                </label>
              </div>
            </div>
            {voiceNotice && <p className="font-annotation text-xs italic text-[#713C37]">{voiceNotice}</p>}

            {/* Page Content with Page-Flip Transition */}
            <AnimatePresence mode="wait">
              <motion.div
                key={pageIndex}
                initial={prefersReduced ? false : { opacity: 0, x: 18 }}
                animate={{ opacity: 1, x: 0 }}
                exit={prefersReduced ? undefined : { opacity: 0, x: -18 }}
                transition={{ duration: 0.28 }}
                className="min-h-[260px] space-y-4 border-y border-[#80603A]/40 py-6"
              >
                <div className="flex justify-between font-heading text-xs uppercase tracking-[0.18em] text-[#898071]">
                  <span>{title}</span>
                  <span>Page {pageIndex + 1} of {pages.length}</span>
                </div>
                <OrnamentalDivider />
                {currentParas.map((para, idx) => (
                  <p
                    key={idx}
                    onClick={() => speakParagraphs(idx)}
                    style={{ fontSize: `${fontSize}px`, lineHeight: lineSpacing }}
                    className={`cursor-pointer font-body transition-colors p-2 ${
                      activeParaIdx === idx ? "bg-[#B28A45]/25 border-l-2 border-[#713C37]" : "hover:bg-[#E8D3AA]/40"
                    }`}
                  >
                    {para}
                  </p>
                ))}
              </motion.div>
            </AnimatePresence>

            {/* Footer Controls & Source Attribution */}
            <div className="flex flex-wrap items-center justify-between gap-3">
              <BrassButton variant="secondary" disabled={pageIndex === 0} onClick={() => goToPage(pageIndex - 1)}>
                ← {t.readerPrev}
              </BrassButton>
              <div className="font-sans text-xs text-[#392419]">
                {t.readerProgress}: {Math.round(((pageIndex + 1) / pages.length) * 100)}%
              </div>
              <BrassButton variant="primary" disabled={pageIndex >= pages.length - 1} onClick={() => goToPage(pageIndex + 1)}>
                {t.readerNext} →
              </BrassButton>
            </div>

            {sourceCredit && (
              <div className="border-t border-[#80603A]/40 pt-3 text-xs font-annotation italic text-[#392419]">
                Source: {sourceCredit} {sourceUrl && <a href={sourceUrl} target="_blank" rel="noreferrer" className="text-[#713C37] underline ml-1">Verify Original Record</a>}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};
