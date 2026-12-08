"use client";

import React, { useEffect, useState } from "react";
import { BrassButton, ParchmentCard, WaxSealBadge } from "@/components/heritage/Primitives";
import { apiFetch } from "@/lib/api";
import { useArchive } from "@/components/layout/ArchiveProvider";
import { ExplorerMascotSVG, VintageTransportSVG, VoyageModeKey } from "./AntiqueIllustrations";

interface ModeDefinition {
  key: VoyageModeKey;
  label: string;
  persona: string;
  quotes: string[];
}

const LOCALIZED_FALLBACK_MODES: Record<"en" | "ta" | "hi", ModeDefinition[]> = {
  en: [
    { key: "walking", label: "Walking", persona: "The wandering explorer", quotes: ["Walking all the way? Your feet deserve a heritage badge!", "Ancient stone steps were carved for unhurried footsteps."] },
    { key: "bicycle", label: "Bicycle", persona: "The free spirit", quotes: ["Breezing along the Cauvery bunds on two wheels—free as a folk ballad!", "Two wheels, dusty palm trails, and a pocket compass!"] },
    { key: "bus", label: "Bus", persona: "The local traveller", quotes: ["No maps? No worries. Even ancient explorers asked the bus conductor!", "Window seat on the town express? Hold your ticket tight!"] },
    { key: "train", label: "Train", persona: "The long-distance adventurer", quotes: ["Are we travelling in a bullock cart today, or shall we take the royal express?", "Pack your leather notebook—hot coffee awaits at the next junction."] },
    { key: "car", label: "Car", persona: "The royal road tripper", quotes: ["Shall we travel like a king or explore like a curious villager?", "Ready to trade your comfortable sofa for a thousand-year-old adventure?"] },
    { key: "bike", label: "Bike", persona: "The wind chaser", quotes: ["Goggles tucked, wind in your scarf—chasing fort ridges and looms!", "Every tight bazaar lane opens to a wind-chasing two-wheeler!"] },
  ],
  ta: [
    { key: "walking", label: "நடைப்பயணம்", persona: "திரியும் ஆய்வாளர்", quotes: ["முழுவதும் நடந்து செல்லப் போகிறீர்களா? உங்கள் பாதங்களுக்கு ஒரு மரபுப் பதக்கம் காத்திருக்கிறது!", "பழமையான கல் மண்டபங்கள் அவசரமற்ற காலடிகளுக்காகவே செதுக்கப்பட்டன."] },
    { key: "bicycle", label: "மிதிவண்டி", persona: "சுதந்திரப் பயணி", quotes: ["காவிரிக் கரையோரம் காற்றோடு மிதிவண்டியில் பயணம் — நாட்டுப்புறப் பாடல் போல இனிமை!", "இரு சக்கரங்கள், பனைமரப் பாதை, கையில் திசைகாட்டி!"] },
    { key: "bus", label: "பேருந்து", persona: "உள்ளூர் பயணி", quotes: ["நிலப்படம் இல்லையா? கவலையில்லை; பேருந்து நடத்துநரிடம் கேட்டாலே ஊர் வரலாறு தெரியும்!", "நகரப் பேருந்தின் ஜன்னல் ஓர இருக்கையா?"] },
    { key: "train", label: "ரயில்", persona: "தொலைதூர சாகசப் பயணி", quotes: ["இன்று மாட்டுவண்டியில் செல்வோமா, அல்லது அரச விரைவு ரயிலைப் பிடிப்போமா?", "குறிப்பேட்டை எடுத்துக் கொள்ளுங்கள் — அடுத்த நிலையத்தில் டிகிரி காபி காத்திருக்கிறது!"] },
    { key: "car", label: "மகிழுந்து", persona: "அரசப் பயண விரும்பி", quotes: ["அரசனைப் போலப் பயணிப்போமா, அல்லது ஆர்வமுள்ள கிராமத்தானைப் போலத் தேடுவோமா?", "ஆயிரம் ஆண்டு காலச் சாகசத்திற்குப் புறப்படத் தயாரா?"] },
    { key: "bike", label: "இருசக்கர வாகனம்", persona: "காற்றைத் துரத்துபவர்", quotes: ["காற்றை வென்று கோட்டை மலைகளையும் நெசவு வீதிகளையும் நோக்கிப் புறப்படுவோம்!", "குறுகிய பழமையான கடைவீதிகள் அனைத்தும் உங்களுக்காகத் திறக்கின்றன!"] },
  ],
  hi: [
    { key: "walking", label: "पैदल यात्रा", persona: "घूमक्कड़ अन्वेषक", quotes: ["पूरा रास्ता पैदल? आपके कदम तो सचमुच धरोहर पदक के हकदार हैं!", "प्राचीन पत्थर की सीढ़ियां इत्मीनान से घूमने वालों के लिए ही तराशी गई थीं!"] },
    { key: "bicycle", label: "साइकिल", persona: "मुक्त यात्री", quotes: ["कावेरी की पगडंडियों पर दो पहियों की सैर—लोकगीत सी आज़ादी!", "दो पहिये, ताड़ के रास्ते और जेब में कम्पास!"] },
    { key: "bus", label: "बस", persona: "स्थानीय यात्री", quotes: ["नक्शा नहीं? चिंता मत कीजिए, प्राचीन खोजी भी कंडक्टर से रास्ता पूछते थे!", "खिड़की वाली सीट मिल गई?"] },
    { key: "train", label: "रेलगाड़ी", persona: "लंबी दूरी का साहसी", quotes: ["आज बैलगाड़ी से चलें या शाही एक्सप्रेस पकड़ें?", "नोटबुक बांध लें—अगले जंक्शन पर गरमागरम फिल्टर कॉफी इंतज़ार कर रही है।"] },
    { key: "car", label: "कार", persona: "शाही सड़क यात्री", quotes: ["राजा की तरह सफर करें या जिज्ञासु ग्रामवासी की तरह खोजबीन?", "हज़ार साल पुराने रोमांच पर निकलने को तैयार हैं?"] },
    { key: "bike", label: "बाइक", persona: "हवा का साथी", quotes: ["तेज़ हवा के संग किलों की पहाड़ियों और बुनकरों की गलियों की सैर!", "हर संकरी ऐतिहासिक गली दोपहिया खोजी के लिए खुल जाती है।"] },
  ],
};

export const TravelCompanionBar: React.FC<{
  selectedMode?: VoyageModeKey;
  onModeChange?: (mode: VoyageModeKey) => void;
  modesFromServer?: ModeDefinition[];
  compact?: boolean;
}> = ({ selectedMode, onModeChange, modesFromServer, compact = false }) => {
  const { lang, t } = useArchive();
  const [mode, setMode] = useState<VoyageModeKey>(selectedMode || "train");
  const [quoteIdx, setQuoteIdx] = useState(0);

  const modesList =
    modesFromServer && modesFromServer.length === 6
      ? modesFromServer
      : LOCALIZED_FALLBACK_MODES[lang] || LOCALIZED_FALLBACK_MODES.en;

  useEffect(() => {
    if (selectedMode) {
      setMode(selectedMode);
      return;
    }
    if (typeof window !== "undefined") {
      const saved = localStorage.getItem("archival_travel_mode") as VoyageModeKey | null;
      if (saved && modesList.some((m) => m.key === saved)) {
        setMode(saved);
      }
      setQuoteIdx(Math.floor(Math.random() * 2));
    }
  }, [selectedMode]);

  const currentDef = modesList.find((m) => m.key === mode) || modesList[3];
  const currentQuote = currentDef.quotes[quoteIdx % currentDef.quotes.length];

  const handleSelectMode = async (next: VoyageModeKey) => {
    setMode(next);
    setQuoteIdx((q) => (q + 1) % 3);
    if (typeof window !== "undefined") {
      localStorage.setItem("archival_travel_mode", next);
    }
    onModeChange?.(next);
    try {
      await apiFetch("/voyage/travel-mode", {
        method: "POST",
        body: JSON.stringify({ mode: next, lang }),
      });
    } catch {
      // Guest persistence kept in localStorage
    }
  };

  return (
    <ParchmentCard accent="terracotta" className="space-y-4">
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-[var(--border-subtle)] pb-4">
        <div className="flex items-center gap-4">
          <div className="shrink-0">
            <ExplorerMascotSVG size={compact ? 64 : 78} />
          </div>
          <div className="space-y-1">
            <WaxSealBadge label={t.voyageCompanionBadge} tone="terracotta" />
            <h3 className="font-display text-2xl sm:text-3xl font-bold text-[var(--text-heading)]">
              {t.voyageCompanionPrompt}
            </h3>
            <div className="border-l-2 border-[var(--accent-gold)] pl-3 font-annotation text-sm italic text-[var(--text-accent)]">
              &ldquo;{currentQuote}&rdquo;
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={() => setQuoteIdx((q) => q + 1)}
            className="border border-[var(--border-primary)] bg-[var(--surface-elevated)] px-3 py-1.5 font-heading text-[10px] uppercase tracking-wider text-[var(--text-primary)] hover:opacity-85"
          >
            {t.anotherQuipBtn}
          </button>
          {!compact && (
            <BrassButton href={`/travel?mode=${mode}`} variant="primary">
              {t.voyageLaunchPlanner}
            </BrassButton>
          )}
        </div>
      </div>

      {/* 6 Vintage Explorer Transport Modes */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
        {modesList.map((m) => {
          const active = mode === m.key;
          return (
            <button
              key={m.key}
              type="button"
              onClick={() => handleSelectMode(m.key)}
              aria-pressed={active}
              className={`flex flex-col items-center text-center border p-3 transition-all ${
                active
                  ? "border-[var(--accent-gold)] bg-[var(--btn-primary-bg)] text-[var(--btn-primary-text)] shadow-parchment -translate-y-0.5"
                  : "border-[var(--border-primary)] bg-[var(--surface-elevated)] text-[var(--text-primary)] hover:border-[var(--accent-gold)]"
              }`}
            >
              <VintageTransportSVG mode={m.key} size={34} />
              <span className="mt-1.5 font-heading text-xs font-bold uppercase tracking-wider">{m.label}</span>
              <span className={`mt-0.5 font-annotation text-[11px] italic leading-tight ${active ? "opacity-90" : "text-[var(--text-muted)]"}`}>
                {m.persona}
              </span>
            </button>
          );
        })}
      </div>
    </ParchmentCard>
  );
};
