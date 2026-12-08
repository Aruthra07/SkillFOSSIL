import type { Metadata } from "next";
import {
  Cinzel,
  Cormorant_Garamond,
  IM_Fell_English,
  Lora,
  Noto_Sans_Devanagari,
  Noto_Sans_Tamil,
  Source_Sans_3,
} from "next/font/google";
import "./globals.css";
import { ArchiveProvider } from "@/components/layout/ArchiveProvider";
import { ArchiveShell } from "@/components/layout/ArchiveShell";

const cormorant = Cormorant_Garamond({
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  variable: "--font-cormorant",
});

const cinzel = Cinzel({
  subsets: ["latin"],
  weight: ["500", "600", "700"],
  variable: "--font-cinzel",
});

const lora = Lora({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-lora",
});

const sourceSans = Source_Sans_3({
  subsets: ["latin"],
  weight: ["400", "600", "700"],
  variable: "--font-source-sans",
});

const imFell = IM_Fell_English({
  subsets: ["latin"],
  weight: ["400"],
  style: ["normal", "italic"],
  variable: "--font-im-fell",
});

const notoTamil = Noto_Sans_Tamil({
  subsets: ["tamil"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-tamil",
});

const notoDevanagari = Noto_Sans_Devanagari({
  subsets: ["devanagari"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-devanagari",
});

export const metadata: Metadata = {
  title: "Archival Explorer — The Living Heritage Archive",
  description:
    "Every Story Deserves to Live Beyond Its Time. Cultural Atlas, GI Heritage, Journeys & Stays, Heritage Journal, and Five Living Preservation Worlds.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="en"
      className={`${cormorant.variable} ${cinzel.variable} ${lora.variable} ${sourceSans.variable} ${imFell.variable} ${notoTamil.variable} ${notoDevanagari.variable}`}
    >
      <body>
        <ArchiveProvider>
          <ArchiveShell>{children}</ArchiveShell>
        </ArchiveProvider>
      </body>
    </html>
  );
}
