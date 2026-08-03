/**
 * API Service Client — Recommendation btw
 * Connects the frontend to the FastAPI Backend.
 */

const API_BASE = import.meta.env.VITE_API_URL || import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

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
  const res = await fetch(`${API_BASE}/auth/steam/login`);
  const data = await res.json();
  return data.url;
}

export async function connectSteamId(steamId: string) {
  try {
    const res = await fetch(`${API_BASE}/auth/steam/connect_id`, {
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
        `Cannot connect to backend (${API_BASE}). If Render backend is spinning up from sleep, please wait 15-20 seconds and click Connect again!`
      );
    }
    throw err;
  }
}

export async function fetchUserProfile() {
  const res = await fetch(`${API_BASE}/user`, {
    headers: { ...getAuthHeader() },
  });
  if (!res.ok) throw new Error("Unauthenticated");
  return res.json();
}

export async function fetchUserStats() {
  const res = await fetch(`${API_BASE}/user/stats`, {
    headers: { ...getAuthHeader() },
  });
  return res.json();
}

export async function fetchUserLibrary() {
  const res = await fetch(`${API_BASE}/user/library`, {
    headers: { ...getAuthHeader() },
  });
  return res.json();
}

export async function fetchRecommendations(n: number = 20, forceRefresh: boolean = false, offset: number = 0) {
  const res = await fetch(`${API_BASE}/recommendations?n=${n}&offset=${offset}&force_refresh=${forceRefresh}`, {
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
  const res = await fetch(`${API_BASE}/recommendations/similar/${appId}?top_k=${topK}`);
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

  const res = await fetch(`${API_BASE}/games/search?${query.toString()}`);
  return res.json();
}

export async function fetchTags() {
  const res = await fetch(`${API_BASE}/games/tags`);
  return res.json();
}

export async function submitFeedback(appId: number, feedbackType: "like" | "dislike" | "own" | "not_interested" | "play_later") {
  const res = await fetch(`${API_BASE}/feedback`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...getAuthHeader(),
    },
    body: JSON.stringify({ app_id: appId, feedback_type: feedbackType }),
  });
  return res.json();
}

export async function fetchSystemStats() {
  const res = await fetch(`${API_BASE}/stats`);
  return res.json();
}

export async function syncLibrary() {
  const res = await fetch(`${API_BASE}/sync`, {
    method: "POST",
    headers: { ...getAuthHeader() },
  });
  return res.json();
}
