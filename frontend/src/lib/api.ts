export function getApiBase(): string {
  const configured = (process.env.NEXT_PUBLIC_API_BASE_URL || "").trim();
  if (configured) {
    const clean = configured.replace(/\/+$/, "");
    if (clean.endsWith("/api/v1")) return clean;
    return `${clean}/api/v1`;
  }
  if (
    typeof window !== "undefined" &&
    window.location.hostname !== "localhost" &&
    window.location.hostname !== "127.0.0.1"
  ) {
    return "/api/v1";
  }
  return "http://localhost:8000/api/v1";
}

export const API_BASE = getApiBase();

export const API_ORIGIN = API_BASE.replace(/\/api\/v1\/?$/, "");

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
  options: RequestInit & { skipAuth?: boolean } = {}
): Promise<T> {
  const apiBase = getApiBase();
  const { access } = getStoredTokens();
  const headers = new Headers(options.headers || {});
  if (!options.skipAuth && access) {
    headers.set("Authorization", `Bearer ${access}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let res: Response;
  try {
    res = await fetch(`${apiBase}${path}`, {
      ...options,
      headers,
    });
  } catch (err: any) {
    throw new ApiError(
      0,
      `Unable to reach the backend API (${apiBase}). Verify the backend service is deployed and FRONTEND_ORIGIN / CORS allows this site.`
    );
  }

  if (!res.ok) {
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
  return res.json() as Promise<T>;
}
