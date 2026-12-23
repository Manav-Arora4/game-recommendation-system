/**
 * API Service Client — Recommendation btw
 * Connects the frontend to the FastAPI Backend.
 */

export const API_BASE = import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

/* ---------------------------------------------------------------------------
 * Wake-up gate
 * The backend runs on Render's free plan, which sleeps after 15 minutes idle.
 * Waking it takes about a minute, and until the game catalog is loaded every
 * request fails (as a CORS error, then as a 503). So every API call first waits
 * until a light probe succeeds, and the UI shows a "waking up" bar meanwhile.
 * ------------------------------------------------------------------------- */

export type BackendStatus = "checking" | "waking" | "ready" | "down";

const WAKE_TIMEOUT_MS = 150_000; // give up after 2.5 minutes
const PROBE_INTERVAL_MS = 3_000;
const SHOW_BAR_AFTER_MS = 1_500; // an awake server answers well before this, so no flash

let backendStatus: BackendStatus = "checking";
let wakeStartedAt = Date.now();
const statusListeners = new Set<() => void>();

function setBackendStatus(next: BackendStatus) {
  if (backendStatus === next) return;
  backendStatus = next;
  statusListeners.forEach((fn) => fn());
}

export function getBackendStatus(): BackendStatus {
  return backendStatus;
}

export function getWakeStartedAt(): number {
  return wakeStartedAt;
}

export function subscribeBackendStatus(fn: () => void): () => void {
  statusListeners.add(fn);
  return () => statusListeners.delete(fn);
}

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

async function probeBackend(): Promise<boolean> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 30_000);
  try {
    // Needs the catalog, so it only succeeds once the server can really answer
    const res = await fetch(`${API_BASE}/games/search?page_size=1`, { signal: controller.signal });
    return res.ok;
  } catch {
    return false;
  } finally {
    clearTimeout(timer);
  }
}

let readyPromise: Promise<void> | null = null;

function ensureBackend(): Promise<void> {
  if (backendStatus === "ready") return Promise.resolve();
  if (!readyPromise) {
    wakeStartedAt = Date.now();
    setBackendStatus("checking");
    const showBar = setTimeout(() => {
      if (backendStatus === "checking") setBackendStatus("waking");
    }, SHOW_BAR_AFTER_MS);
    readyPromise = (async () => {
      while (Date.now() - wakeStartedAt < WAKE_TIMEOUT_MS) {
        if (await probeBackend()) {
          clearTimeout(showBar);
          setBackendStatus("ready");
          return;
        }
        setBackendStatus("waking");
        await sleep(PROBE_INTERVAL_MS);
      }
      clearTimeout(showBar);
      setBackendStatus("down");
      readyPromise = null; // the Retry button starts a fresh wait
    })();
  }
  return readyPromise;
}

/** Start waking the server again after it timed out (the bar's Retry button). */
export function retryBackend(): Promise<void> {
  return ensureBackend();
}

/** fetch, but only once the backend is awake. */
async function apiFetch(input: string, init?: RequestInit): Promise<Response> {
  await ensureBackend();
  return fetch(input, init);
}

// Start waking the server as soon as the page loads, before any call needs it
ensureBackend();

function getAuthHeader(): Record<string, string> {
  const token = localStorage.getItem("steam_jwt_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export interface RecommendationGame {
  app_id: number;
  title: string;
  rating?: string;
  positive_ratio?: number;
  price_final?: number;
  tags?: string[];
  match_score?: number;
  hybrid_score?: number;
  match_pct?: number;
  explanation?: string;
  confidence?: "High" | "Medium" | "Low";
  image?: string;
}

export async function getSteamLoginUrl(): Promise<string> {
  const res = await apiFetch(`${API_BASE}/auth/steam/login`);
  const data = await res.json();
  return data.url;
}

export async function connectSteamId(steamId: string) {
  try {
    const res = await apiFetch(`${API_BASE}/auth/steam/connect_id`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ steam_id: steamId }),
    });
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `Server error (${res.status})`);
    }
    return res.json();
  } catch (err: any) {
    if (err.name === "TypeError" || err.message === "Failed to fetch") {
      throw new Error(
        `Cannot connect to backend (${API_BASE}). The server may still be waking up: please wait a moment and click Connect again.`
      );
    }
    throw err;
  }
}

export async function fetchUserProfile() {
  const res = await apiFetch(`${API_BASE}/user`, {
    headers: { ...getAuthHeader() },
  });
  if (!res.ok) throw new Error("Unauthenticated");
  return res.json();
}

export async function fetchUserStats() {
  const res = await apiFetch(`${API_BASE}/user/stats`, {
    headers: { ...getAuthHeader() },
  });
  return res.json();
}

export async function fetchUserLibrary() {
  const res = await apiFetch(`${API_BASE}/user/library`, {
    headers: { ...getAuthHeader() },
  });
  return res.json();
}

export async function fetchRecommendations(n: number = 20, forceRefresh: boolean = false, offset: number = 0) {
  const res = await apiFetch(`${API_BASE}/recommendations?n=${n}&offset=${offset}&force_refresh=${forceRefresh}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...getAuthHeader(),
    },
  });
  if (!res.ok) throw new Error("Failed to fetch recommendations");
  return res.json();
}

export async function fetchSimilarGames(appId: number, topK: number = 10) {
  const res = await apiFetch(`${API_BASE}/recommendations/similar/${appId}?top_k=${topK}`);
  return res.json();
}

export async function searchGames(params: {
  q?: string;
  tags?: string[];
  min_positive_ratio?: number;
  max_price?: number;
  page?: number;
  page_size?: number;
}) {
  const query = new URLSearchParams();
  if (params.q) query.append("q", params.q);
  if (params.tags) params.tags.forEach((t) => query.append("tags", t));
  if (params.min_positive_ratio) query.append("min_positive_ratio", String(params.min_positive_ratio));
  if (params.max_price !== undefined) query.append("max_price", String(params.max_price));
  if (params.page) query.append("page", String(params.page));
  if (params.page_size) query.append("page_size", String(params.page_size));

  const res = await apiFetch(`${API_BASE}/games/search?${query.toString()}`);
  return res.json();
}

export async function fetchTopToday(limit = 8) {
  const res = await apiFetch(`${API_BASE}/games/top-today?limit=${limit}`);
  return res.json();
}

export async function fetchTags() {
  const res = await apiFetch(`${API_BASE}/games/tags`);
  return res.json();
}

export async function submitFeedback(appId: number, feedbackType: "like" | "dislike" | "own" | "not_interested" | "play_later") {
  const res = await apiFetch(`${API_BASE}/feedback`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...getAuthHeader(),
    },
    body: JSON.stringify({ app_id: appId, feedback_type: feedbackType }),
  });
  if (!res.ok) throw new Error("Failed to save feedback");
  return res.json();
}

export async function fetchSystemStats() {
  const res = await apiFetch(`${API_BASE}/stats`);
  return res.json();
}

export async function syncLibrary() {
  const res = await apiFetch(`${API_BASE}/sync`, {
    method: "POST",
    headers: { ...getAuthHeader() },
  });
  return res.json();
}
