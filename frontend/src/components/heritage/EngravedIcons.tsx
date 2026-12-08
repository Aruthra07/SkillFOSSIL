import React from "react";

export interface EngravedIconProps {
  className?: string;
  size?: number;
  title?: string;
}

const baseProps = (size: number, className?: string, title?: string) => ({
  width: size,
  height: size,
  viewBox: "0 0 64 64",
  fill: "none",
  xmlns: "http://www.w3.org/2000/svg",
  className: className || "inline-block shrink-0",
  role: title ? "img" : undefined,
  "aria-label": title,
  "aria-hidden": title ? undefined : true,
});

export const BrassCompassIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <circle cx="32" cy="32" r="26" stroke="#80603A" strokeWidth="2" fill="#F4E8CE" fillOpacity="0.45" />
    <circle cx="32" cy="32" r="22" stroke="#B28A45" strokeWidth="1" strokeDasharray="2 3" />
    <path d="M32 8V14M32 50V56M8 32H14M50 32H56" stroke="#392419" strokeWidth="1.6" />
    <polygon points="32,14 37,32 32,29 27,32" fill="#713C37" stroke="#211811" strokeWidth="1" />
    <polygon points="32,50 37,32 32,35 27,32" fill="#B28A45" stroke="#211811" strokeWidth="1" />
    <circle cx="32" cy="32" r="3" fill="#392419" stroke="#F4E8CE" strokeWidth="1" />
  </svg>
);

export const MagnifyingGlassIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <circle cx="27" cy="27" r="16" stroke="#392419" strokeWidth="2.2" fill="#F4E8CE" fillOpacity="0.4" />
    <circle cx="27" cy="27" r="12" stroke="#B28A45" strokeWidth="1" />
    <path d="M21 22C23 19.5 26 18.5 29 19" stroke="#80603A" strokeWidth="1.4" strokeLinecap="round" />
    <path d="M38.5 38.5L54 54" stroke="#392419" strokeWidth="4" strokeLinecap="round" />
    <path d="M40 40L52 52" stroke="#B28A45" strokeWidth="1.4" strokeLinecap="round" />
  </svg>
);

export const AntiqueTelescopeIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <path d="M10 42L48 16L54 25L16 50Z" stroke="#392419" strokeWidth="1.8" fill="#B28A45" fillOpacity="0.28" />
    <path d="M23 33L28 41M36 24L41 32" stroke="#80603A" strokeWidth="2" />
    <path d="M32 36L24 56M32 36L40 56M32 36V56" stroke="#392419" strokeWidth="1.8" strokeLinecap="round" />
  </svg>
);

export const RolledParchmentIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <path d="M16 14H46C49 14 51 17 51 20V46C51 49 49 52 46 52H18C14 52 12 49 12 46V18C12 15 14 14 16 14Z" fill="#F4E8CE" stroke="#392419" strokeWidth="1.8" />
    <circle cx="16" cy="17" r="3.5" fill="#E8D3AA" stroke="#80603A" strokeWidth="1.4" />
    <circle cx="46" cy="49" r="3.5" fill="#E8D3AA" stroke="#80603A" strokeWidth="1.4" />
    <path d="M21 24H43M21 31H43M21 38H36" stroke="#80603A" strokeWidth="1.4" strokeLinecap="round" />
  </svg>
);

export const QuillInkIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <path d="M50 10C38 14 26 26 22 44L32 38C40 31 48 22 50 10Z" fill="#F4E8CE" stroke="#392419" strokeWidth="1.8" />
    <path d="M22 44L17 51M30 28L38 24M26 35L33 32" stroke="#80603A" strokeWidth="1.4" />
    <rect x="34" y="40" width="16" height="14" rx="2" fill="#392419" stroke="#B28A45" strokeWidth="1.5" />
    <rect x="38" y="36" width="8" height="4" fill="#80603A" />
  </svg>
);

export const AntiqueKeyIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <circle cx="20" cy="24" r="9" stroke="#392419" strokeWidth="2" fill="#B28A45" fillOpacity="0.25" />
    <circle cx="20" cy="24" r="4" stroke="#80603A" strokeWidth="1.4" />
    <path d="M28 28L52 50M43 41L48 36M47 45L52 40" stroke="#392419" strokeWidth="2.2" strokeLinecap="round" />
  </svg>
);

export const HourglassIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <path d="M18 10H46M18 54H46" stroke="#392419" strokeWidth="2.4" strokeLinecap="round" />
    <path d="M22 10V18C22 25 32 29 32 32C32 35 22 39 22 46V54H42V46C42 39 32 35 32 32C32 29 42 25 42 18V10" stroke="#80603A" strokeWidth="1.8" fill="#F4E8CE" fillOpacity="0.45" />
    <path d="M25 50H39L32 42L25 50Z" fill="#B28A45" />
  </svg>
);

export const SailingShipIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <path d="M12 42H52L46 50H18L12 42Z" fill="#392419" stroke="#80603A" strokeWidth="1.6" />
    <path d="M32 12V42" stroke="#392419" strokeWidth="2" />
    <path d="M32 14C41 19 44 29 44 38H32V14Z" fill="#F4E8CE" stroke="#80603A" strokeWidth="1.5" />
    <path d="M30 18C22 22 19 30 19 37H30V18Z" fill="#E8D3AA" stroke="#80603A" strokeWidth="1.5" />
    <path d="M10 54C16 51 22 51 28 54C34 57 40 57 46 54C50 52 53 52 56 54" stroke="#80603A" strokeWidth="1.4" strokeLinecap="round" />
  </svg>
);

export const ArchivalLanternIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <path d="M26 12H38M22 18H42L44 46H20L22 18Z" stroke="#392419" strokeWidth="1.8" fill="#B28A45" fillOpacity="0.2" />
    <path d="M32 25C29 29 29 34 32 37C35 34 35 29 32 25Z" fill="#A65F43" />
    <path d="M18 46H46M28 12C28 8 36 8 36 12" stroke="#392419" strokeWidth="1.8" strokeLinecap="round" />
  </svg>
);

export const VintageCameraIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <rect x="10" y="20" width="44" height="30" rx="2" fill="#392419" stroke="#B28A45" strokeWidth="1.8" />
    <rect x="20" y="13" width="16" height="7" fill="#80603A" stroke="#392419" strokeWidth="1.5" />
    <circle cx="32" cy="35" r="10" fill="#F4E8CE" stroke="#B28A45" strokeWidth="2" />
    <circle cx="32" cy="35" r="5" fill="#211811" stroke="#80603A" strokeWidth="1.2" />
  </svg>
);

export const AncientBooksIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <rect x="12" y="14" width="12" height="38" fill="#713C37" stroke="#211811" strokeWidth="1.5" />
    <rect x="25" y="10" width="14" height="42" fill="#45513A" stroke="#211811" strokeWidth="1.5" />
    <path d="M40 16L52 19L46 52L35 49Z" fill="#80603A" stroke="#211811" strokeWidth="1.5" />
    <path d="M14 22H22M28 18H36M28 42H36" stroke="#B28A45" strokeWidth="1.4" />
  </svg>
);

export const WaxSealEmblem: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <path
      d="M32 6L37 10L43 8L46 14L53 15L53 22L58 27L55 33L58 39L52 44L52 50L45 52L42 57L35 55L32 59L28 55L21 57L18 52L12 50L12 44L6 39L9 33L6 27L11 22L11 15L18 14L21 8L27 10Z"
      fill="#713C37"
      stroke="#392419"
      strokeWidth="1.6"
    />
    <circle cx="32" cy="32" r="15" stroke="#B28A45" strokeWidth="1.5" fill="none" />
    <path d="M32 22V42M24 32H40" stroke="#F4E8CE" strokeWidth="1.5" />
  </svg>
);

export const MuseumArtifactIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <path d="M24 14H40L37 22C42 26 44 35 40 44H24C20 35 22 26 27 22L24 14Z" fill="#A65F43" fillOpacity="0.35" stroke="#392419" strokeWidth="1.8" />
    <path d="M20 44H44V52H20V44Z" fill="#80603A" stroke="#211811" strokeWidth="1.6" />
    <path d="M24 28H40M23 34H41" stroke="#713C37" strokeWidth="1.2" />
  </svg>
);

export const TempleArchitectureIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <path d="M32 8L37 15H27L32 8Z" fill="#B28A45" stroke="#392419" strokeWidth="1.4" />
    <path d="M23 15H41L44 24H20L23 15Z" fill="#E8D3AA" stroke="#392419" strokeWidth="1.5" />
    <path d="M18 24H46L49 34H15L18 24Z" fill="#F4E8CE" stroke="#392419" strokeWidth="1.5" />
    <rect x="14" y="34" width="36" height="16" fill="#E8D3AA" stroke="#392419" strokeWidth="1.6" />
    <path d="M22 34V50M32 34V50M42 34V50M10 50H54" stroke="#392419" strokeWidth="1.6" />
  </svg>
);

export const AntiqueMapMarkerIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <path d="M32 54C32 54 48 37 48 25C48 16.2 40.8 9 32 9C23.2 9 16 16.2 16 25C16 37 32 54 32 54Z" fill="#A65F43" fillOpacity="0.3" stroke="#392419" strokeWidth="2" />
    <circle cx="32" cy="25" r="6" fill="#713C37" stroke="#F4E8CE" strokeWidth="1.5" />
  </svg>
);

export const TraditionalLoomToolsIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <rect x="12" y="14" width="40" height="36" stroke="#392419" strokeWidth="2" fill="#F4E8CE" fillOpacity="0.4" />
    <path d="M20 14V50M28 14V50M36 14V50M44 14V50" stroke="#80603A" strokeWidth="1.3" />
    <path d="M10 32C18 27 46 27 54 32C46 37 18 37 10 32Z" fill="#A65F43" stroke="#211811" strokeWidth="1.5" />
  </svg>
);

export const HandcraftedVesselIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <path d="M22 14H42L39 20C47 25 49 38 41 48H23C15 38 17 25 25 20L22 14Z" fill="#A65F43" fillOpacity="0.4" stroke="#392419" strokeWidth="1.8" />
    <path d="M20 31H44M21 37H43" stroke="#B28A45" strokeWidth="1.6" />
  </svg>
);

export const IlluminatedManuscriptIcon: React.FC<EngravedIconProps> = ({ className, size = 36, title }) => (
  <svg {...baseProps(size, className, title)}>
    <rect x="12" y="10" width="40" height="44" fill="#F4E8CE" stroke="#392419" strokeWidth="2" />
    <rect x="16" y="14" width="32" height="36" stroke="#B28A45" strokeWidth="1.2" />
    <rect x="20" y="18" width="10" height="10" fill="#713C37" stroke="#B28A45" strokeWidth="1.2" />
    <path d="M34 20H44M34 26H44M20 34H44M20 40H44M20 46H36" stroke="#392419" strokeWidth="1.4" />
  </svg>
);
