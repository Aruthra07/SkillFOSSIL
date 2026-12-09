const PRODUCTION_API_BASE = "https://skillfossil.onrender.com/api/v1";

function isLoopbackUrl(value: string): boolean {
  const low = value.trim().toLowerCase();
  return (
    low.includes("://localhost") ||
    low.includes("://127.0.0.1") ||
    low.startsWith("localhost") ||
    low.startsWith("127.0.0.1")
  );
}

let _warnedConfig = false;

export function getApiBase(): string {
  const configured = (process.env.NEXT_PUBLIC_API_BASE_URL || "").trim();
  const isProdBuild = process.env.NODE_ENV === "production";
  const isBrowser = typeof window !== "undefined";
  const isLocalHost =
    isBrowser &&
    (window.location.hostname === "localhost" ||
      window.location.hostname === "127.0.0.1");

  if (configured) {
    // Guard against accidentally imported localhost env vars (e.g. from .env.example) in production
    const disallowLoopback = isProdBuild || (isBrowser && !isLocalHost);
    if (disallowLoopback && isLoopbackUrl(configured)) {
      if (!_warnedConfig) {
        _warnedConfig = true;
        console.warn(
          "[SkillFOSSIL] Ignoring loopback NEXT_PUBLIC_API_BASE_URL in production; using https://skillfossil.onrender.com/api/v1. Update NEXT_PUBLIC_API_BASE_URL in Vercel Environment Variables."
        );
      }
    } else {
      const clean = configured.replace(/\/+$/, "");
      if (clean.endsWith("/api/v1")) return clean;
      return `${clean}/api/v1`;
    }
  } else if (isProdBuild || (isBrowser && !isLocalHost)) {
    if (!_warnedConfig) {
      _warnedConfig = true;
      console.warn(
        "[SkillFOSSIL] NEXT_PUBLIC_API_BASE_URL was unset in production; using https://skillfossil.onrender.com/api/v1."
      );
    }
  }

  if (!isProdBuild && (!isBrowser || isLocalHost)) {
    return "http://localhost:8000/api/v1";
  }

  return PRODUCTION_API_BASE;
}

export function getApiOrigin(): string {
  const base = getApiBase();
  if (!base) return "";
  return base.replace(/\/api\/v1\/?$/, "");
}

export const API_BASE = getApiBase();

export const API_ORIGIN = getApiOrigin();

/**
 * Normalize public image URLs across Wikimedia CDN, museums, and signed backend paths.
 * Rejects local-device paths (file://, C:\, /Users/, etc.) so production pages never
 * request private filesystem or local-network resources.
 */
export function normalizeMediaUrl(rawUrl?: string | null): string {
  const trimmed = (rawUrl || "").trim();
  if (!trimmed) return "";

  const lower = trimmed.toLowerCase();
  if (
    lower.startsWith("file://") ||
    /^[a-z]:[\\/]/i.test(trimmed) ||
    lower.startsWith("/users/") ||
    lower.startsWith("/home/") ||
    lower.startsWith("/var/")
  ) {
    return "";
  }

  // Never preserve stale localhost backend origins in remote browser sessions
  if (typeof window !== "undefined") {
    const host = window.location.hostname;
    if (
      host !== "localhost" &&
      host !== "127.0.0.1" &&
      (lower.startsWith("http://localhost") || lower.startsWith("http://127.0.0.1"))
    ) {
      const origin = getApiOrigin();
      const rel = trimmed.replace(/^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?/i, "");
      return origin && rel.startsWith("/") ? `${origin}${rel}` : "";
    }
  }

  if (trimmed.startsWith("/api/")) {
    const origin = getApiOrigin();
    return origin ? `${origin}${trimmed}` : trimmed;
  }

  if (lower.startsWith("https://thumb.wikimedia.org/")) {
    return "https://upload.wikimedia.org/" + trimmed.slice("https://thumb.wikimedia.org/".length);
  }
  if (lower.startsWith("http://thumb.wikimedia.org/")) {
    return "https://upload.wikimedia.org/" + trimmed.slice("http://thumb.wikimedia.org/".length);
  }
  if (lower.startsWith("http://upload.wikimedia.org/")) {
    return "https://upload.wikimedia.org/" + trimmed.slice("http://upload.wikimedia.org/".length);
  }
  if (lower.startsWith("http://commons.wikimedia.org/")) {
    return "https://commons.wikimedia.org/" + trimmed.slice("http://commons.wikimedia.org/".length);
  }

  return trimmed;
}

const TOKEN_KEY = "lha_access_token";
const REFRESH_KEY = "lha_refresh_token";

export function getStoredTokens() {
  if (typeof window === "undefined") return { access: null, refresh: null };
  return {
    access: window.localStorage.getItem(TOKEN_KEY),
    refresh: window.localStorage.getItem(REFRESH_KEY),
  };
}

export function setStoredTokens(access: string | null, refresh: string | null) {
  if (typeof window === "undefined") return;
  if (access) window.localStorage.setItem(TOKEN_KEY, access);
  else window.localStorage.removeItem(TOKEN_KEY);
  if (refresh) window.localStorage.setItem(REFRESH_KEY, refresh);
  else window.localStorage.removeItem(REFRESH_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function apiFetch<T = any>(
  path: string,
  options: RequestInit & { skipAuth?: boolean; timeoutMs?: number } = {}
): Promise<T> {
  const apiBase = getApiBase();
  if (!apiBase) {
    throw new ApiError(
      0,
      "NEXT_PUBLIC_API_BASE_URL is not configured for this environment."
    );
  }

  const { access } = getStoredTokens();
  const headers = new Headers(options.headers || {});
  if (!options.skipAuth && access) {
    headers.set("Authorization", `Bearer ${access}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const method = (options.method || "GET").toUpperCase();
  const isRetryableGet = method === "GET";
  const maxAttempts = isRetryableGet ? 2 : 1;
  const timeoutMs = options.timeoutMs ?? 28000;

  let lastErr: any = null;
  for (let attempt = 0; attempt < maxAttempts; attempt++) {
    const controller = new AbortController();
    const externalSignal = options.signal;
    let abortedByCaller = false;
    const onExternalAbort = () => {
      abortedByCaller = true;
      controller.abort();
    };
    if (externalSignal) {
      if (externalSignal.aborted) {
        abortedByCaller = true;
        controller.abort();
      } else {
        externalSignal.addEventListener("abort", onExternalAbort, { once: true });
      }
    }
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    let res: Response;
    try {
      res = await fetch(`${apiBase}${path}`, {
        ...options,
        headers,
        signal: controller.signal,
      });
    } catch (err: any) {
      clearTimeout(timer);
      if (externalSignal) externalSignal.removeEventListener("abort", onExternalAbort);
      if (abortedByCaller) {
        throw new ApiError(0, "Request cancelled.");
      }
      lastErr = new ApiError(
        0,
        err?.name === "AbortError"
          ? `Request to the archive server timed out (${apiBase}). The server may still be waking up; please retry.`
          : `Unable to reach the backend API (${apiBase}). Verify the backend service is awake and FRONTEND_ORIGIN / CORS allows this site.`
      );
      if (attempt + 1 < maxAttempts) {
        await new Promise((r) => setTimeout(r, 1200));
        continue;
      }
      throw lastErr;
    }

    clearTimeout(timer);
    if (externalSignal) externalSignal.removeEventListener("abort", onExternalAbort);

    if (res.ok) {
      return res.json() as Promise<T>;
    }

    // Retry once automatically when a free-tier Render service returns transient 502/503/504 during cold wake-up
    if (isRetryableGet && [502, 503, 504].includes(res.status) && attempt + 1 < maxAttempts) {
      await new Promise((r) => setTimeout(r, 1500));
      continue;
    }

    let detail = `Archive request failed (${res.status})`;
    const ct = res.headers.get("content-type") || "";
    if (ct.includes("application/json")) {
      try {
        const errJson = await res.json();
        if (errJson?.detail) detail = errJson.detail;
      } catch {
        // ignore parse issues
      }
    } else if (res.status === 404 && apiBase === "/api/v1") {
      detail =
        "Backend API endpoint not found at /api/v1. Set NEXT_PUBLIC_API_BASE_URL in the Frontend Vercel project to your deployed Backend URL (ending in /api/v1) and redeploy.";
    }
    throw new ApiError(res.status, detail);
  }

  throw lastErr || new ApiError(0, "Archive request failed.");
}
