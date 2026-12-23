import { useEffect, useState } from "react";
import { motion } from "motion/react";
import { rise, stagger, trackMouse } from "./fx";
import { ArrowRight, ExternalLink, Heart } from "lucide-react";
import { FeaturedCarousel } from "./FeaturedCarousel";
import { SteamImage } from "./SteamImage";
import { Game } from "./GameCard";
import { isSaved, saveGame } from "../services/wishlist";
import { fetchUserLibrary } from "../services/api";

interface HomeViewProps {
  recs: Game[];
  topRated: Game[];
  loading: boolean;
  syncing: boolean;
  onSeeAllRecs: () => void;
  onSeeLibrary: () => void;
  onBrowse: () => void;
}

const storeUrl = (id: number) => `https://store.steampowered.com/app/${id}`;

function PanelHeading({ title, action, onClick }: { title: string; action: string; onClick: () => void }) {
  return (
    <div className="flex items-baseline justify-between gap-3 mb-3">
      <h2 className="text-base font-bold">{title}</h2>
      <button onClick={onClick} className="flex items-center gap-1 text-xs font-bold text-brand-bright hover:underline">
        {action} <ArrowRight className="w-3.5 h-3.5" />
      </button>
    </div>
  );
}

function Poster({ game }: { game: Game }) {
  const [saved, setSaved] = useState(() => isSaved(game.id));
  return (
    <motion.li
      variants={rise}
      whileHover={{ y: -8 }}
      onMouseMove={trackMouse}
      className="spotlight group relative aspect-[3/4] overflow-hidden rounded-2xl bg-surface"
    >
      <a href={storeUrl(game.id)} target="_blank" rel="noopener noreferrer" className="block w-full h-full">
        <SteamImage
          appId={game.id}
          artworkType="library"
          alt=""
          className="w-full h-full object-cover transition-transform duration-300 group-hover:scale-105"
        />
        <span className="absolute inset-x-2 bottom-2 rounded-xl bg-ink/85 px-3 py-2 text-center">
          <span className="block truncate text-sm font-extrabold">{game.title}</span>
          <span className="block truncate text-xs text-dim">{game.reasonRecommended}</span>
        </span>
      </a>
      <button
        onClick={() => {
          saveGame(game);
          setSaved(true);
        }}
        aria-label={saved ? `${game.title} is saved` : `Save ${game.title}`}
        className="absolute top-2 left-2 grid place-items-center w-9 h-9 rounded-xl bg-ink/75 hover:bg-ink"
      >
        <Heart className={`w-4 h-4 ${saved ? "fill-heart text-heart" : "text-white"}`} />
      </button>
    </motion.li>
  );
}

export function HomeView({ recs, topRated, loading, syncing, onSeeAllRecs, onSeeLibrary, onBrowse }: HomeViewProps) {
  const [library, setLibrary] = useState<any[]>([]);

  // Refetch once a sync finishes
  useEffect(() => {
    if (syncing) return;
    fetchUserLibrary()
      .then((data) => setLibrary(Array.isArray(data) ? data : []))
      .catch(() => {});
  }, [syncing]);

  // The banner shows the first picks, so the side list continues after them
  const sidePicks = recs.length > 9 ? recs.slice(6, 9) : recs.slice(1, 4);

  return (
    <div className="grid gap-5 lg:grid-cols-[250px_minmax(0,1fr)] xl:grid-cols-[280px_minmax(0,1fr)]">
      <div className="order-2 lg:order-1 flex flex-col gap-5">
        <section className="rounded-2xl bg-surface p-4">
          <PanelHeading title="Recommended" action="All" onClick={onSeeAllRecs} />
          <motion.ul key={sidePicks.length} variants={stagger} initial="hidden" animate="show" className="space-y-3">
            {sidePicks.map((game) => (
              <motion.li key={game.id} variants={rise} whileHover={{ x: 4 }}>
                <a
                  href={storeUrl(game.id)}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="relative block h-[92px] overflow-hidden rounded-xl bg-raised"
                >
                  <SteamImage appId={game.id} alt="" className="w-full h-full object-cover" />
                  <span className="absolute inset-x-1.5 bottom-1.5 flex items-center justify-between gap-2 rounded-lg bg-ink/85 px-2.5 py-1 text-xs font-bold">
                    <span className="truncate">{game.title}</span>
                    <ExternalLink className="w-3.5 h-3.5 shrink-0" />
                  </span>
                </a>
              </motion.li>
            ))}
            {!sidePicks.length && <li className="text-sm text-dim">{loading ? "Loading…" : "Nothing yet."}</li>}
          </motion.ul>
        </section>

        <section className="rounded-2xl bg-surface p-4 flex-1">
          <PanelHeading title="Most played" action="Library" onClick={onSeeLibrary} />
          <ul className="space-y-3">
            {library.slice(0, 3).map((g) => (
              <li key={g.app_id} className="flex items-center gap-3">
                <SteamImage appId={g.app_id} alt="" className="w-14 h-14 shrink-0 rounded-lg object-cover bg-raised" />
                <span className="min-w-0">
                  <span className="block truncate text-sm font-bold">{g.title}</span>
                  <span className="block text-xs text-dim tabular-nums">{g.playtime_hours} hours played</span>
                </span>
              </li>
            ))}
            {!library.length && <li className="text-sm text-dim">No synced games yet.</li>}
          </ul>
        </section>
      </div>

      <div className="order-1 lg:order-2 min-w-0 flex flex-col gap-5">
        <FeaturedCarousel games={recs} loading={loading || syncing} />
        <section>
          <PanelHeading title="Top rated on Steam" action="Browse all" onClick={onBrowse} />
          <motion.ul
            key={topRated.length}
            variants={stagger}
            initial="hidden"
            animate="show"
            className="grid grid-cols-2 sm:grid-cols-4 gap-3 xl:gap-4"
          >
            {topRated.slice(0, 4).map((game) => (
              <Poster key={game.id} game={game} />
            ))}
          </motion.ul>
        </section>
      </div>
    </div>
  );
}
