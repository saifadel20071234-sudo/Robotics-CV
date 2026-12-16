import { showcaseApiRequest, showcaseDownloadReport } from "./showcaseClient";

const TOKEN_KEY = "pharmasort_jwt";

export function isShowcaseMode(): boolean {
  if (import.meta.env.VITE_STATIC_SHOWCASE === "true") return true;
  if (typeof window !== "undefined") {
    const h = window.location.hostname.toLowerCase();
    return h.endsWith(".github.io") || h === "github.io";
  }
  return false;
}

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
): Promise<T> {
  if (isShowcaseMode()) {
    return showcaseApiRequest<T>(path, options);
  }
  const token = getStoredToken();
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body && typeof options.body === "string") {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const resp = await fetch(path, {
    ...options,
    headers,
    credentials: "include",
  });

  if (!resp.ok) {
    let msg = `خطأ في الخادم (${resp.status})`;
    try {
      const data = await resp.json();
      msg = data?.error?.message || data?.detail || msg;
    } catch {
      // ignore parse failure
    }
    if (resp.status === 401 && !path.includes("/auth/login")) {
      setStoredToken(null);
    }
    throw new ApiError(msg, resp.status);
  }

  if (resp.status === 204) {
    return undefined as T;
  }
  return (await resp.json()) as T;
}

export async function downloadReport(path: string, fallbackFilename: string): Promise<void> {
  if (isShowcaseMode()) {
    return showcaseDownloadReport(path, fallbackFilename);
  }
  const token = getStoredToken();
  const headers = new Headers();
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  const resp = await fetch(path, { headers, credentials: "include" });
  if (!resp.ok) {
    throw new ApiError("تعذر تصدير التقرير", resp.status);
  }
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = fallbackFilename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
