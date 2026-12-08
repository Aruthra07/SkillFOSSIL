"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ChevronDown, Menu, Search, ShieldCheck, X } from "lucide-react";
import {
  AncientBooksIcon,
  AntiqueKeyIcon,
  BrassCompassIcon,
  MagnifyingGlassIcon,
  QuillInkIcon,
  RolledParchmentIcon,
  WaxSealEmblem,
} from "@/components/heritage/EngravedIcons";
import { LANGUAGE_OPTIONS, SupportedLang } from "@/lib/i18n";
import { ThemeMode, useArchive } from "./ArchiveProvider";

interface NavItem {
  href: string;
  label: string;
}

interface NavGroup {
  id: string;
  label: string;
  icon: React.ReactNode;
  items: NavItem[];
}

export const ArchiveShell: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, lang, setLang, theme, setTheme, t, logout } = useArchive();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [openDropdown, setOpenDropdown] = useState<string | null>(null);
  const [mobileExpanded, setMobileExpanded] = useState<string>("compendium");
  const [quickQuery, setQuickQuery] = useState("");
  const navRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const onDocClick = (e: MouseEvent) => {
      if (navRef.current && !navRef.current.contains(e.target as Node)) {
        setOpenDropdown(null);
      }
    };
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  useEffect(() => {
    setOpenDropdown(null);
    setMobileOpen(false);
  }, [pathname]);

  const groups: NavGroup[] = [
    {
      id: "compendium",
      label: t.navCompendium,
      icon: <BrassCompassIcon size={18} />,
      items: [
        { href: "/atlas", label: t.linkAtlas },
        { href: "/gi", label: t.linkGI },
        { href: "/travel", label: t.linkTravel },
        { href: "/dispatch", label: t.linkJournal },
        { href: "/hall", label: t.linkHall },
        { href: "/exhibitions", label: t.linkExhibitions },
        { href: "/how-it-works", label: t.linkHowItWorks },
        { href: "/about", label: t.linkAbout },
      ],
    },
    {
      id: "personal",
      label: t.navPersonal,
      icon: <RolledParchmentIcon size={18} />,
      items: [
        { href: user ? "/echo" : "/echo/intro", label: t.linkEcho },
        { href: user ? "/memory-bridge" : "/memory-bridge/intro", label: t.linkMemoryBridge },
        { href: "/my-collections", label: t.linkMyCollections },
        { href: "/saved", label: t.linkSaved },
        { href: "/expeditions", label: t.linkExpeditions },
        { href: "/timeline", label: t.linkTimeline },
      ],
    },
    {
      id: "community",
      label: t.navCommunity,
      icon: <QuillInkIcon size={18} />,
      items: [
        { href: "/contributions", label: t.linkContributions },
        { href: "/discover", label: t.linkSharedDiscoveries },
        { href: "/notifications", label: t.linkNotifications },
        { href: "/contribute", label: t.secContribute },
      ],
    },
    {
      id: "explore",
      label: t.navExplore,
      icon: <MagnifyingGlassIcon size={18} />,
      items: [
        { href: "/search", label: t.linkSearch },
        { href: "/culture", label: t.prodCultureGraph },
        { href: "/skills", label: t.prodSkillFossil },
        { href: "/heritage", label: t.prodHeritageAR },
      ],
    },
  ];

  const handleQuickSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (!quickQuery.trim()) return;
    router.push(`/search?q=${encodeURIComponent(quickQuery.trim())}`);
    setMobileOpen(false);
  };

  return (
    <div className="min-h-screen flex flex-col">
      {/* Compact 5-Group Leather Header */}
      <header ref={navRef} className="leather-header sticky top-0 z-40 shadow-ledger">
        <div className="mx-auto max-w-[1440px] px-3 sm:px-5">
          <div className="flex h-16 items-center justify-between gap-2">
            {/* Brand Identity: ARCHIVAL EXPLORER */}
            <Link href="/" className="flex items-center gap-2 group min-w-0 shrink">
              <BrassCompassIcon size={32} className="shrink-0 transition-transform duration-500 group-hover:rotate-45" />
              <div className="min-w-0">
                <div className="font-heading text-xs sm:text-sm xl:text-base font-bold tracking-[0.1em] sm:tracking-[0.14em] text-[var(--nav-text)] truncate">
                  {t.brandTitle}
                </div>
                <div className="hidden sm:block font-sans text-[9px] xl:text-[10px] uppercase tracking-[0.16em] text-[var(--accent-gold)] truncate">
                  {t.brandSubtitle}
                </div>
              </div>
            </Link>

            {/* Desktop 5-Group Compact Navigation */}
            <nav className="hidden lg:flex items-center gap-0.5 xl:gap-1 shrink-0" aria-label="Archival Navigation Groups">
              {groups.map((grp) => {
                const isOpen = openDropdown === grp.id;
                const hasActive = grp.items.some((i) => pathname === i.href || pathname.startsWith(i.href + "/"));
                return (
                  <div key={grp.id} className="relative">
                    <button
                      type="button"
                      onClick={() => setOpenDropdown(isOpen ? null : grp.id)}
                      aria-expanded={isOpen}
                      className={`flex items-center gap-1 border px-2 xl:px-2.5 py-1.5 font-heading text-[10px] xl:text-[11px] uppercase tracking-[0.06em] xl:tracking-[0.1em] whitespace-nowrap transition-colors ${
                        isOpen || hasActive
                          ? "border-[var(--accent-gold)] bg-black/25 text-[var(--nav-muted)]"
                          : "border-transparent text-[var(--nav-text)] hover:border-[var(--border-primary)]"
                      }`}
                    >
                      {grp.icon}
                      <span>{grp.label}</span>
                      <ChevronDown className={`h-3 w-3 shrink-0 transition-transform ${isOpen ? "rotate-180" : ""}`} />
                    </button>

                    {isOpen && (
                      <div className="absolute left-0 mt-2 w-64 border border-[var(--border-primary)] bg-[var(--surface-card)] text-[var(--text-primary)] shadow-ledger z-50 py-1.5">
                        <div className="border-b border-[var(--border-subtle)] px-4 py-1.5 font-heading text-[10px] uppercase tracking-[0.18em] text-[var(--text-accent)]">
                          {grp.label}
                        </div>
                        {grp.items.map((item) => (
                          <Link
                            key={item.href}
                            href={item.href}
                            className={`block px-4 py-2 text-xs font-sans transition-colors hover:bg-[var(--surface-elevated)] ${
                              pathname === item.href ? "font-bold text-[var(--text-accent)]" : ""
                            }`}
                          >
                            {item.label}
                          </Link>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}

              {/* Group 5: ACCOUNT */}
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setOpenDropdown(openDropdown === "account" ? null : "account")}
                  aria-expanded={openDropdown === "account"}
                  className={`flex items-center gap-1.5 border px-3 py-1.5 font-heading text-[11px] uppercase tracking-[0.12em] transition-colors ${
                    openDropdown === "account"
                      ? "border-[var(--accent-gold)] bg-black/25 text-[var(--nav-muted)]"
                      : "border-transparent text-[var(--nav-text)] hover:border-[var(--border-primary)]"
                  }`}
                >
                  <AntiqueKeyIcon size={16} />
                  <span className="max-w-[115px] truncate">{user ? user.profile.display_name : t.navAccount}</span>
                  <ChevronDown className={`h-3 w-3 shrink-0 transition-transform ${openDropdown === "account" ? "rotate-180" : ""}`} />
                </button>

                {openDropdown === "account" && (
                  <div className="absolute right-0 mt-2 w-64 border border-[var(--border-primary)] bg-[var(--surface-card)] text-[var(--text-primary)] shadow-ledger z-50 py-1.5">
                    {user ? (
                      <>
                        <div className="border-b border-[var(--border-subtle)] px-4 py-2">
                          <div className="font-heading text-xs font-bold uppercase">{user.profile.display_name}</div>
                          <div className="font-sans text-[11px] uppercase text-[var(--text-accent)]">{user.role.replace("_", " ")}</div>
                        </div>
                        <Link href="/profile" className="block px-4 py-2 text-xs hover:bg-[var(--surface-elevated)]">{t.linkProfile}</Link>
                        <Link href="/settings" className="block px-4 py-2 text-xs hover:bg-[var(--surface-elevated)]">{t.linkSettings}</Link>
                        <Link href="/privacy" className="block px-4 py-2 text-xs hover:bg-[var(--surface-elevated)]">{t.linkPrivacy}</Link>
                        {(user.role === "admin" || user.role === "reviewer") && (
                          <Link href="/admin" className="flex items-center gap-2 border-t border-[var(--border-subtle)] px-4 py-2 text-xs font-semibold text-[var(--text-accent)] hover:bg-[var(--surface-elevated)]">
                            <ShieldCheck className="h-3.5 w-3.5" /> {t.linkAdmin}
                          </Link>
                        )}
                        <button
                          onClick={async () => {
                            await logout();
                            setOpenDropdown(null);
                            router.push("/");
                          }}
                          className="w-full border-t border-[var(--border-subtle)] px-4 py-2 text-left text-xs font-semibold text-[var(--text-accent)] hover:bg-[var(--surface-elevated)]"
                        >
                          {t.linkSignOut}
                        </button>
                      </>
                    ) : (
                      <>
                        <Link href="/login" className="block px-4 py-2 text-xs font-semibold hover:bg-[var(--surface-elevated)]">{t.linkSignIn}</Link>
                        <Link href="/register" className="block px-4 py-2 text-xs hover:bg-[var(--surface-elevated)]">{t.linkRegister}</Link>
                        <Link href="/profile" className="block px-4 py-2 text-xs hover:bg-[var(--surface-elevated)]">{t.linkProfile}</Link>
                      </>
                    )}
                  </div>
                )}
              </div>
            </nav>

            {/* Right Utility Controls: Search, Theme, Language, Mobile Menu */}
            <div className="flex items-center gap-1.5 shrink-0">
              <form onSubmit={handleQuickSearch} className="hidden 2xl:flex items-center border border-[var(--border-primary)] bg-black/25 px-2 py-1">
                <input
                  type="search"
                  value={quickQuery}
                  onChange={(e) => setQuickQuery(e.target.value)}
                  placeholder={t.searchPlaceholder}
                  aria-label={t.linkSearch}
                  className="w-24 bg-transparent text-xs text-[var(--nav-text)] placeholder-[var(--nav-muted)]/70 focus:outline-none font-sans"
                />
                <button type="submit" aria-label={t.linkSearch} className="text-[var(--accent-gold)]">
                  <Search className="h-3.5 w-3.5" />
                </button>
              </form>

              <label className="sr-only" htmlFor="theme-selector">Theme</label>
              <select
                id="theme-selector"
                value={theme}
                onChange={(e) => setTheme(e.target.value as ThemeMode)}
                className="hidden sm:block max-w-[130px] border border-[var(--border-primary)] bg-black/30 px-1.5 py-1 font-sans text-[11px] text-[var(--nav-text)]"
              >
                <option value="daylight">{t.themeDaylight}</option>
                <option value="candlelight">{t.themeCandlelight}</option>
                <option value="night">{t.themeNight}</option>
              </select>

              <label className="sr-only" htmlFor="lang-selector">Language</label>
              <select
                id="lang-selector"
                value={lang}
                onChange={(e) => setLang(e.target.value as SupportedLang)}
                className="hidden sm:block max-w-[96px] border border-[var(--border-primary)] bg-black/30 px-1.5 py-1 font-sans text-[11px] text-[var(--nav-text)]"
              >
                {LANGUAGE_OPTIONS.map((opt) => (
                  <option key={opt.code} value={opt.code}>
                    {opt.native}
                  </option>
                ))}
              </select>

              <button
                onClick={() => setMobileOpen((m) => !m)}
                aria-label="Toggle Menu"
                className="lg:hidden border border-[var(--border-primary)] p-1.5 text-[var(--nav-text)]"
              >
                {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
              </button>
            </div>
          </div>

          {/* Mobile Collapsible Group Drawer */}
          {mobileOpen && (
            <div className="lg:hidden border-t border-[var(--border-subtle)] py-4 space-y-3 max-h-[80vh] overflow-y-auto">
              <form onSubmit={handleQuickSearch} className="flex gap-2">
                <input
                  value={quickQuery}
                  onChange={(e) => setQuickQuery(e.target.value)}
                  placeholder={t.searchPlaceholder}
                  className="flex-1 min-w-0 border border-[var(--border-primary)] bg-black/25 px-3 py-1.5 text-xs text-[var(--nav-text)]"
                />
                <button type="submit" className="border border-[var(--accent-gold)] px-3 py-1 text-xs font-heading uppercase shrink-0">
                  {t.navExplore}
                </button>
              </form>

              <div className="grid grid-cols-2 gap-2 sm:hidden">
                <select
                  aria-label="Mobile Theme"
                  value={theme}
                  onChange={(e) => setTheme(e.target.value as ThemeMode)}
                  className="w-full border border-[var(--border-primary)] bg-black/30 px-2 py-1.5 font-sans text-xs text-[var(--nav-text)]"
                >
                  <option value="daylight">{t.themeDaylight}</option>
                  <option value="candlelight">{t.themeCandlelight}</option>
                  <option value="night">{t.themeNight}</option>
                </select>
                <select
                  aria-label="Mobile Language"
                  value={lang}
                  onChange={(e) => setLang(e.target.value as SupportedLang)}
                  className="w-full border border-[var(--border-primary)] bg-black/30 px-2 py-1.5 font-sans text-xs text-[var(--nav-text)]"
                >
                  {LANGUAGE_OPTIONS.map((opt) => (
                    <option key={opt.code} value={opt.code}>
                      {opt.native}
                    </option>
                  ))}
                </select>
              </div>

              {groups.map((grp) => {
                const expanded = mobileExpanded === grp.id;
                return (
                  <div key={grp.id} className="border border-[var(--border-subtle)]">
                    <button
                      type="button"
                      onClick={() => setMobileExpanded(expanded ? "" : grp.id)}
                      className="w-full flex items-center justify-between px-3 py-2 font-heading text-xs uppercase tracking-[0.14em]"
                    >
                      <span className="flex items-center gap-2">{grp.icon}{grp.label}</span>
                      <ChevronDown className={`h-3.5 w-3.5 transition-transform ${expanded ? "rotate-180" : ""}`} />
                    </button>
                    {expanded && (
                      <div className="border-t border-[var(--border-subtle)] bg-black/15 py-1">
                        {grp.items.map((item) => (
                          <Link key={item.href} href={item.href} className="block px-5 py-1.5 text-xs font-sans hover:underline">
                            {item.label}
                          </Link>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}

              <div className="border border-[var(--border-subtle)] p-3 flex flex-wrap gap-3 text-xs font-heading uppercase">
                {user ? (
                  <>
                    <Link href="/profile">{t.linkProfile}</Link>
                    {(user.role === "admin" || user.role === "reviewer") && <Link href="/admin">{t.linkAdmin}</Link>}
                    <button onClick={() => logout()} className="text-[var(--accent-gold)]">{t.linkSignOut}</button>
                  </>
                ) : (
                  <>
                    <Link href="/login">{t.linkSignIn}</Link>
                    <Link href="/register">{t.linkRegister}</Link>
                  </>
                )}
              </div>
            </div>
          )}
        </div>
      </header>

      <main className="flex-1">{children}</main>

      {/* Historical Ledger Footer */}
      <footer className="border-t-2 border-[var(--nav-border)] bg-[var(--nav-bg)] text-[var(--nav-muted)]">
        <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6">
          <div className="grid grid-cols-1 gap-8 md:grid-cols-4">
            <div className="md:col-span-2 space-y-3">
              <div className="flex items-center gap-3">
                <WaxSealEmblem size={30} />
                <span className="font-heading text-base font-bold tracking-[0.16em] text-[var(--nav-text)]">
                  {t.brandTitle} — {t.brandSubtitle}
                </span>
              </div>
              <p className="font-body text-sm leading-relaxed max-w-lg">{t.footerDesc}</p>
              <p className="font-annotation text-xs italic text-[var(--accent-gold)]">{t.scriptNotice}</p>
            </div>

            <div>
              <h3 className="font-heading text-xs uppercase tracking-[0.18em] text-[var(--accent-gold)] mb-3">
                {t.secFiveWorlds}
              </h3>
              <ul className="space-y-2 text-xs font-sans">
                <li><Link href="/culture" className="hover:underline">01 · {t.prodCultureGraph}</Link></li>
                <li><Link href="/echo/intro" className="hover:underline">02 · {t.prodEchoArchive}</Link></li>
                <li><Link href="/memory-bridge/intro" className="hover:underline">03 · {t.prodMemoryBridge}</Link></li>
                <li><Link href="/skills" className="hover:underline">04 · {t.prodSkillFossil}</Link></li>
                <li><Link href="/heritage" className="hover:underline">05 · {t.prodHeritageAR}</Link></li>
              </ul>
            </div>

            <div>
              <h3 className="font-heading text-xs uppercase tracking-[0.18em] text-[var(--accent-gold)] mb-3">
                {t.navCompendium}
              </h3>
              <ul className="space-y-2 text-xs font-sans">
                <li><Link href="/atlas" className="hover:underline">{t.linkAtlas}</Link></li>
                <li><Link href="/gi" className="hover:underline">{t.linkGI}</Link></li>
                <li><Link href="/travel" className="hover:underline">{t.linkTravel}</Link></li>
                <li><Link href="/dispatch" className="inline-flex items-center gap-1 hover:underline"><AncientBooksIcon size={14} /> {t.linkJournal}</Link></li>
                <li><Link href="/exhibitions" className="hover:underline">{t.linkExhibitions}</Link></li>
                <li><Link href="/my-collections" className="hover:underline">{t.linkMyCollections}</Link></li>
              </ul>
            </div>
          </div>
          <div className="mt-8 border-t border-[var(--border-subtle)] pt-6 flex flex-col sm:flex-row justify-between gap-2 text-[11px] font-sans opacity-80">
            <span>{t.footerMotto}</span>
            <span>{t.tagline}</span>
          </div>
        </div>
      </footer>
    </div>
  );
};
