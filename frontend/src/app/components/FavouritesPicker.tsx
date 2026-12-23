import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import { Loader2, Search, X } from "lucide-react";
import { searchGames, submitFeedback } from "../services/api";
import { SteamImage } from "./SteamImage";

interface Pick {
  app_id: number;
  title: string;
}

const NEEDED = 3;

/** For people with no synced library: three favourites give the recommender something to go on. */
export function FavouritesPicker({ onDone }: { onDone: () => void }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Pick[]>([]);
  const [picks, setPicks] = useState<Pick[]>([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (query.trim().length < 2) return setResults([]);
    let stale = false;
    const wait = setTimeout(() => {
      searchGames({ q: query.trim(), page_size: 6 })
        .then((data) => !stale && setResults(data?.results ?? []))
        .catch(() => !stale && setResults([]));
    }, 250);
    return () => {
      stale = true;
      clearTimeout(wait);
    };
  }, [query]);

  const add = (game: Pick) => {
    setPicks((now) => (now.length < NEEDED && !now.some((p) => p.app_id === game.app_id) ? [...now, game] : now));
    setQuery("");
  };

  const save = async () => {
    setSaving(true);
    setError("");
    try {
      for (const p of picks) await submitFeedback(p.app_id, "like");
      onDone();
    } catch {
      setError("Your picks could not be saved. Try again.");
      setSaving(false);
    }
  };

  return (
    <section aria-labelledby="favourites-title" className="rounded-2xl bg-surface p-5 space-y-4">
      <div>
        <h2 id="favourites-title" className="text-xl font-extrabold">Pick {NEEDED} games you love</h2>
        <p className="text-sm text-dim">No library is synced, so these are popular games. Your picks make them yours.</p>
      </div>

      {picks.length < NEEDED && (
        <label className="flex items-center gap-2 rounded-full bg-raised px-4 py-2.5 focus-within:ring-2 focus-within:ring-blue-500">
          <Search className="w-4 h-4 text-dim" aria-hidden="true" />
          <span className="sr-only">Search for a game you love</span>
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search for a game"
            className="w-full bg-transparent text-sm outline-none"
          />
        </label>
      )}

      {results.length > 0 && (
        <ul className="grid gap-3 grid-cols-2 sm:grid-cols-3 lg:grid-cols-6">
          {results.map((game) => (
            <li key={game.app_id}>
              <button onClick={() => add(game)} className="block w-full overflow-hidden rounded-xl bg-raised text-left hover:ring-2 hover:ring-blue-500">
                <SteamImage appId={game.app_id} alt="" className="w-full aspect-[460/215] object-contain" />
                <span className="block truncate px-2.5 py-1.5 text-xs font-bold">{game.title}</span>
              </button>
            </li>
          ))}
        </ul>
      )}

      <div className="flex flex-wrap items-center gap-2">
        <AnimatePresence>
          {picks.map((p) => (
            <motion.button
              key={p.app_id}
              initial={{ scale: 0.8, opacity: 0.2 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.8, opacity: 0 }}
              onClick={() => setPicks((now) => now.filter((x) => x.app_id !== p.app_id))}
              aria-label={`Remove ${p.title}`}
              className="flex items-center gap-1.5 rounded-full bg-raised px-3 py-1.5 text-xs font-bold"
            >
              {p.title} <X className="w-3.5 h-3.5" />
            </motion.button>
          ))}
        </AnimatePresence>
        <button
          onClick={save}
          disabled={picks.length < NEEDED || saving}
          className="ml-auto flex items-center gap-2 rounded-full bg-brand px-5 py-2 text-sm font-bold disabled:opacity-40"
        >
          {saving && <Loader2 className="w-4 h-4 animate-spin" />}
          {picks.length < NEEDED ? `${picks.length} of ${NEEDED} picked` : "Show my picks"}
        </button>
      </div>
      {error && <p role="alert" className="text-sm text-red-400">{error}</p>}
    </section>
  );
}
