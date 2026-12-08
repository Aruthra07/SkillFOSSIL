"use client";

import React from "react";

export type VoyageModeKey = "walking" | "bicycle" | "bus" | "train" | "car" | "bike";

export const ExplorerMascotSVG: React.FC<{ size?: number; className?: string }> = ({ size = 84, className = "" }) => (
  <svg width={size} height={size} viewBox="0 0 120 120" fill="none" xmlns="http://www.w3.org/2000/svg" className={className} aria-hidden="true">
    {/* Brass explorer collar & cape */}
    <circle cx="60" cy="60" r="54" fill="#F4E8CE" stroke="#B28A45" strokeWidth="2.5" />
    <circle cx="60" cy="60" r="48" stroke="#80603A" strokeWidth="1" strokeDasharray="3 4" />
    {/* Explorer hat */}
    <path d="M26 42C36 33 84 33 94 42C82 46 38 46 26 42Z" fill="#713C37" stroke="#211811" strokeWidth="2" />
    <path d="M38 40L44 21C52 17 68 17 76 21L82 40Z" fill="#80603A" stroke="#211811" strokeWidth="2" />
    <path d="M40 36H80" stroke="#B28A45" strokeWidth="3" />
    {/* Face & spectacles */}
    <circle cx="60" cy="57" r="16" fill="#E8D3AA" stroke="#392419" strokeWidth="2" />
    <circle cx="53" cy="55" r="4.5" fill="#F4E8CE" stroke="#392419" strokeWidth="1.6" />
    <circle cx="67" cy="55" r="4.5" fill="#F4E8CE" stroke="#392419" strokeWidth="1.6" />
    <path d="M57.5 55H62.5" stroke="#392419" strokeWidth="1.6" />
    <circle cx="53" cy="55" r="1.5" fill="#211811" />
    <circle cx="67" cy="55" r="1.5" fill="#211811" />
    {/* Warm smiling beard / moustache curl */}
    <path d="M50 64C55 68 65 68 70 64" stroke="#392419" strokeWidth="2" strokeLinecap="round" />
    {/* Coat & satchel */}
    <path d="M34 98C36 80 46 74 60 74C74 74 84 80 86 98Z" fill="#45513A" stroke="#211811" strokeWidth="2" />
    <path d="M46 76L72 98" stroke="#B28A45" strokeWidth="3.5" strokeLinecap="round" />
    {/* Mini handheld brass compass */}
    <circle cx="88" cy="82" r="10" fill="#F4E8CE" stroke="#B28A45" strokeWidth="2" />
    <polygon points="88,75 91,82 88,89 85,82" fill="#713C37" />
  </svg>
);

export const RotaryTelephoneSVG: React.FC<{ dialRotation?: number; size?: number }> = ({ dialRotation = 0, size = 190 }) => {
  const digits = [1, 2, 3, 4, 5, 6, 7, 8, 9, 0];
  return (
    <svg width={size} height={size} viewBox="0 0 220 210" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      {/* Walnut base */}
      <rect x="26" y="156" width="168" height="22" rx="4" fill="#392419" stroke="#B28A45" strokeWidth="2" />
      {/* Body cradle */}
      <path d="M48 156L62 84H158L172 156H48Z" fill="#5B3624" stroke="#211811" strokeWidth="2.5" />
      {/* Receiver forks */}
      <path d="M74 84V66M146 84V66" stroke="#B28A45" strokeWidth="5" strokeLinecap="round" />
      {/* Antique Handset */}
      <path d="M36 56C44 38 176 38 184 56L176 72C168 62 156 62 146 66H74C64 62 52 62 44 72L36 56Z" fill="#211811" stroke="#B28A45" strokeWidth="2" />
      <ellipse cx="42" cy="64" rx="14" ry="8" fill="#80603A" stroke="#211811" strokeWidth="2" />
      <ellipse cx="178" cy="64" rx="14" ry="8" fill="#80603A" stroke="#211811" strokeWidth="2" />
      {/* Backing dial plate (numbers stationary underneath) */}
      <circle cx="110" cy="120" r="36" fill="#F4E8CE" stroke="#B28A45" strokeWidth="3" />
      {/* Rotating brass finger-wheel */}
      <g style={{ transform: `rotate(${dialRotation}deg)`, transformOrigin: "110px 120px", transition: "transform 0.55s cubic-bezier(0.22, 1, 0.36, 1)" }}>
        <circle cx="110" cy="120" r="31" fill="rgba(178, 138, 69, 0.28)" stroke="#80603A" strokeWidth="1.5" />
        {digits.map((d, i) => {
          const angle = (-65 + i * 28) * (Math.PI / 180);
          const hx = 110 + Math.cos(angle) * 22;
          const hy = 120 + Math.sin(angle) * 22;
          return (
            <g key={d}>
              <circle cx={hx} cy={hy} r="5.2" fill="#211811" stroke="#B28A45" strokeWidth="1.2" />
              <text x={hx} y={hy + 2.5} textAnchor="middle" fill="#F4E8CE" fontSize="6.5" fontFamily="serif" fontWeight="bold">
                {d}
              </text>
            </g>
          );
        })}
      </g>
      {/* Center Emblem */}
      <circle cx="110" cy="120" r="11" fill="#713C37" stroke="#B28A45" strokeWidth="2" />
      <circle cx="110" cy="120" r="3.5" fill="#F4E8CE" />
      {/* Brass Finger Stop */}
      <path d="M138 142L147 137" stroke="#E8D3AA" strokeWidth="3.5" strokeLinecap="round" />
    </svg>
  );
};

export const VintageTransportSVG: React.FC<{ mode: VoyageModeKey; size?: number }> = ({ mode, size = 34 }) => {
  const p = { width: size, height: size, viewBox: "0 0 64 64", fill: "none", xmlns: "http://www.w3.org/2000/svg", "aria-hidden": true as const };
  switch (mode) {
    case "walking":
      return (
        <svg {...p}>
          <path d="M22 14L20 52" stroke="#80603A" strokeWidth="2.6" strokeLinecap="round" />
          <path d="M16 42H34V49H16C14 49 14 42 16 42Z" fill="#713C37" stroke="#211811" strokeWidth="1.6" />
          <path d="M32 34H48V42H32Z" fill="#A65F43" stroke="#211811" strokeWidth="1.6" />
          <circle cx="38" cy="22" r="5" fill="#E8D3AA" stroke="#392419" strokeWidth="1.6" />
        </svg>
      );
    case "bicycle":
      return (
        <svg {...p}>
          <circle cx="18" cy="42" r="10" stroke="#392419" strokeWidth="2.2" fill="#F4E8CE" fillOpacity="0.4" />
          <circle cx="46" cy="42" r="10" stroke="#392419" strokeWidth="2.2" fill="#F4E8CE" fillOpacity="0.4" />
          <path d="M18 42L29 26H40L46 42M29 26L33 42H18M38 22H44" stroke="#713C37" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );
    case "bus":
      return (
        <svg {...p}>
          <rect x="10" y="18" width="44" height="26" rx="4" fill="#A65F43" stroke="#211811" strokeWidth="2" />
          <rect x="14" y="23" width="10" height="9" fill="#F4E8CE" />
          <rect x="27" y="23" width="10" height="9" fill="#F4E8CE" />
          <rect x="40" y="23" width="10" height="9" fill="#F4E8CE" />
          <circle cx="20" cy="46" r="5" fill="#211811" stroke="#B28A45" strokeWidth="1.5" />
          <circle cx="44" cy="46" r="5" fill="#211811" stroke="#B28A45" strokeWidth="1.5" />
        </svg>
      );
    case "train":
      return (
        <svg {...p}>
          <rect x="10" y="22" width="38" height="20" rx="2" fill="#45513A" stroke="#211811" strokeWidth="2" />
          <path d="M40 14H48V22H40Z" fill="#713C37" stroke="#211811" strokeWidth="1.6" />
          <path d="M14 14H20V22H14Z" fill="#B28A45" stroke="#211811" strokeWidth="1.6" />
          <path d="M48 34L56 42H48Z" fill="#713C37" stroke="#211811" strokeWidth="1.5" />
          <circle cx="20" cy="46" r="4.5" fill="#211811" stroke="#B28A45" strokeWidth="1.5" />
          <circle cx="32" cy="46" r="4.5" fill="#211811" stroke="#B28A45" strokeWidth="1.5" />
          <circle cx="43" cy="46" r="4.5" fill="#211811" stroke="#B28A45" strokeWidth="1.5" />
          <path d="M8 52H56" stroke="#80603A" strokeWidth="2" />
        </svg>
      );
    case "car":
      return (
        <svg {...p}>
          <path d="M12 36L18 24H42L50 34H54V43H10V36H12Z" fill="#713C37" stroke="#211811" strokeWidth="2" />
          <path d="M21 26H39L44 33H17L21 26Z" fill="#F4E8CE" />
          <circle cx="20" cy="44" r="5" fill="#211811" stroke="#B28A45" strokeWidth="1.6" />
          <circle cx="44" cy="44" r="5" fill="#211811" stroke="#B28A45" strokeWidth="1.6" />
        </svg>
      );
    case "bike":
      return (
        <svg {...p}>
          <circle cx="17" cy="43" r="8.5" stroke="#211811" strokeWidth="2.4" fill="#F4E8CE" fillOpacity="0.35" />
          <circle cx="47" cy="43" r="8.5" stroke="#211811" strokeWidth="2.4" fill="#F4E8CE" fillOpacity="0.35" />
          <path d="M17 43L27 31H41L47 43M27 31L22 23H16M37 31L42 23H48" stroke="#A65F43" strokeWidth="2.6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      );
  }
};

export const PocketWatchProgressSVG: React.FC<{ percent: number; size?: number }> = ({ percent, size = 68 }) => {
  const clamped = Math.max(0, Math.min(100, percent));
  const deg = -90 + (clamped / 100) * 360;
  return (
    <svg width={size} height={size} viewBox="0 0 80 80" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
      <circle cx="40" cy="11" r="5" stroke="#B28A45" strokeWidth="2.2" />
      <rect x="36" y="15" width="8" height="5" fill="#80603A" />
      <circle cx="40" cy="45" r="26" fill="#F4E8CE" stroke="#B28A45" strokeWidth="3" />
      <circle cx="40" cy="45" r="21" stroke="#80603A" strokeWidth="1" strokeDasharray="2 3" />
      <path d="M40 24V28M40 62V66M19 45H23M57 45H61" stroke="#392419" strokeWidth="1.8" />
      <g style={{ transform: `rotate(${deg}deg)`, transformOrigin: "40px 45px", transition: "transform 0.6s ease-out" }}>
        <line x1="40" y1="45" x2="55" y2="45" stroke="#713C37" strokeWidth="2.4" strokeLinecap="round" />
      </g>
      <circle cx="40" cy="45" r="3" fill="#211811" />
    </svg>
  );
};

export const VoyageTrailConnector: React.FC<{ label?: string; variant?: "left-to-right" | "right-to-left" }> = ({
  label,
  variant = "left-to-right",
}) => (
  <div className="relative py-2 my-1 select-none" aria-hidden="true">
    <svg
      viewBox="0 0 1200 68"
      className="w-full h-14 overflow-visible"
      fill="none"
      preserveAspectRatio="none"
    >
      {variant === "left-to-right" ? (
        <path
          d="M 120 6 C 280 56, 480 8, 600 34 C 740 60, 960 12, 1080 62"
          stroke="var(--accent-gold)"
          strokeWidth="2.2"
          strokeDasharray="7 7"
        />
      ) : (
        <path
          d="M 1080 6 C 900 54, 720 12, 600 34 C 460 56, 260 12, 120 62"
          stroke="var(--accent-burgundy)"
          strokeWidth="2.2"
          strokeDasharray="7 7"
        />
      )}
      <circle cx={variant === "left-to-right" ? 120 : 1080} cy="8" r="5" fill="var(--accent-gold)" />
      <circle cx="600" cy="34" r="6" fill="var(--accent-burgundy)" stroke="var(--accent-gold)" strokeWidth="2" />
      <circle cx={variant === "left-to-right" ? 1080 : 120} cy="60" r="5" fill="var(--accent-forest)" />
    </svg>
    {label && (
      <div className="absolute inset-0 flex items-center justify-center">
        <span className="border border-[var(--accent-gold)] bg-[var(--surface-card)] px-3 py-0.5 font-annotation text-xs italic text-[var(--text-accent)] shadow-sm">
          {label}
        </span>
      </div>
    )}
  </div>
);
