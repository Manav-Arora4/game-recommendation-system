import type { Game } from "../components/GameCard";
import { submitFeedback } from "./api";

const KEY = "saved_wishlist_games";

export function isSaved(appId: number): boolean {
  try {
    return JSON.parse(localStorage.getItem(KEY) || "[]").some((g: Game) => g.id === appId);
  } catch {
    return false;
  }
}

/** Keep a game for later, both in this browser and as feedback on the server. */
export function saveGame(game: Game): void {
  submitFeedback(game.id, "play_later").catch(() => {});
  try {
    const list: Game[] = JSON.parse(localStorage.getItem(KEY) || "[]");
    if (!list.some((g) => g.id === game.id)) {
      localStorage.setItem(KEY, JSON.stringify([...list, game]));
      window.dispatchEvent(new Event("wishlist_updated"));
    }
  } catch {
    /* storage unavailable: the server copy still counts */
  }
}
