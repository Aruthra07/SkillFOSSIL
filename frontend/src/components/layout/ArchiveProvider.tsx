"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiFetch, getStoredTokens, setStoredTokens } from "@/lib/api";
import { SupportedLang, UI_STRINGS } from "@/lib/i18n";
import { AuthUser } from "@/lib/types";

export type ThemeMode = "daylight" | "candlelight" | "night";

interface ArchiveContextValue {
  user: AuthUser | null;
  loading: boolean;
  lang: SupportedLang;
  setLang: (l: SupportedLang) => void;
  theme: ThemeMode;
  setTheme: (m: ThemeMode) => void;
  t: (typeof UI_STRINGS)["en"];
  refreshUser: () => Promise<void>;
  logout: () => Promise<void>;
}

const ArchiveContext = createContext<ArchiveContextValue | null>(null);

export const ArchiveProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [lang, setLangState] = useState<SupportedLang>("en");
  const [theme, setThemeState] = useState<ThemeMode>("daylight");

  useEffect(() => {
    if (typeof window !== "undefined") {
      const savedLang = window.localStorage.getItem("lha_lang") as SupportedLang | null;
      if (savedLang && savedLang in UI_STRINGS) {
        setLangState(savedLang);
        document.documentElement.lang = savedLang;
      } else {
        const navLang = (navigator.language || "en").slice(0, 2).toLowerCase();
        if (navLang === "ta" || navLang === "hi") {
          setLangState(navLang as SupportedLang);
          document.documentElement.lang = navLang;
        }
      }
      const savedTheme = window.localStorage.getItem("lha_theme") as ThemeMode | null;
      if (savedTheme && ["daylight", "candlelight", "night"].includes(savedTheme)) {
        setThemeState(savedTheme);
        document.documentElement.setAttribute("data-theme", savedTheme);
      }
    }
  }, []);

  const setLang = useCallback((next: SupportedLang) => {
    setLangState(next);
    if (typeof window !== "undefined") {
      window.localStorage.setItem("lha_lang", next);
      document.documentElement.lang = next;
      const { access } = getStoredTokens();
      if (access) {
        apiFetch("/preferences", { method: "PUT", body: JSON.stringify({ language_code: next }) }).catch(() => {});
      }
    }
  }, []);

  const setTheme = useCallback((next: ThemeMode) => {
    setThemeState(next);
    if (typeof window !== "undefined") {
      window.localStorage.setItem("lha_theme", next);
      document.documentElement.setAttribute("data-theme", next);
      const { access } = getStoredTokens();
      if (access) {
        apiFetch("/preferences", { method: "PUT", body: JSON.stringify({ theme_mode: next }) }).catch(() => {});
      }
    }
  }, []);

  const refreshUser = useCallback(async () => {
    const { access } = getStoredTokens();
    if (!access) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const [me, prefs] = await Promise.all([
        apiFetch<AuthUser>("/auth/me"),
        apiFetch<{ language_code: string; theme_mode: ThemeMode }>("/preferences").catch(() => null),
      ]);
      setUser(me);
      const prefLang = (prefs?.language_code || me.profile?.preferred_language) as SupportedLang | undefined;
      if (prefLang && prefLang in UI_STRINGS) {
        setLangState(prefLang);
        if (typeof document !== "undefined") document.documentElement.lang = prefLang;
      }
      if (prefs?.theme_mode && ["daylight", "candlelight", "night"].includes(prefs.theme_mode)) {
        setThemeState(prefs.theme_mode);
        if (typeof document !== "undefined") {
          document.documentElement.setAttribute("data-theme", prefs.theme_mode);
        }
      }
    } catch {
      setStoredTokens(null, null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshUser();
  }, [refreshUser]);

  const logout = useCallback(async () => {
    try {
      await apiFetch("/auth/logout", { method: "POST" });
    } catch {
      // ignore
    }
    setStoredTokens(null, null);
    setUser(null);
  }, []);

  return (
    <ArchiveContext.Provider
      value={{
        user,
        loading,
        lang,
        setLang,
        theme,
        setTheme,
        t: UI_STRINGS[lang],
        refreshUser,
        logout,
      }}
    >
      {children}
    </ArchiveContext.Provider>
  );
};

export function useArchive() {
  const ctx = useContext(ArchiveContext);
  if (!ctx) throw new Error("useArchive must be used within ArchiveProvider");
  return ctx;
}
