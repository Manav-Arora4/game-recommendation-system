import { useState, useEffect } from "react";
import { ChevronLeft, ChevronRight, ExternalLink, Heart, Loader2 } from "lucide-react";
import { SteamImage } from "./SteamImage";
import { Game } from "./GameCard";
import { isSaved, saveGame } from "../services/wishlist";
import { motion } from "motion/react";
import { ProgressRing, rise, stagger } from "./fx";

interface FeaturedCarouselProps {
  games: Game[];
  loading: boolean;
}

const SLIDES = 6;

export function FeaturedCarousel({ games, loading }: FeaturedCarouselProps) {
  const slides = games.slice(0, SLIDES);
  const [current, setCurrent] = useState(0);
  const [paused, setPaused] = useState(false);
  const [, setSavedTick] = useState(0);
  const index = current < slides.length ? current : 0;
  const game = slides[index];

  useEffect(() => {
    if (paused || slides.length < 2 || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const timer = setInterval(() => setCurrent((c) => (c + 1) % slides.length), 7000);
    return () => clearInterval(timer);
  }, [slides.length, paused]);

  const frame = "relative overflow-hidden rounded-2xl bg-surface";

  if (!game) {
    return (
      <div className={`${frame} min-h-[340px] flex items-center justify-center gap-3 text-dim`}>
        {loading ? (
          <>
            <Loader2 className="w-5 h-5 animate-spin" /> Finding your games…
          </>
        ) : (
          "No recommendations yet. Open Library to sync your Steam games."
        )}
      </div>
    );
  }

  const saved = isSaved(game.id);
  const step = (by: number) => setCurrent((index + by + slides.length) % slides.length);
  const round = "grid place-items-center w-10 h-10 rounded-full bg-black/45 hover:bg-black/70 transition-colors";

  return (
    <section
      aria-label="Featured recommendation"
      className={frame}
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
    >
      <div className="relative aspect-[1920/620] overflow-hidden">
        {/* Art that is not banner-shaped keeps its own shape over a blurred copy of itself */}
        <SteamImage
          key={`blur-${game.id}`}
          appId={game.id}
          artworkType="hero"
          alt=""
          aria-hidden="true"
          loading="eager"
          className="absolute inset-0 w-full h-full object-cover blur-2xl opacity-50"
        />
        <SteamImage
          key={`art-${game.id}`}
          appId={game.id}
          artworkType="hero"
          alt=""
          loading="eager"
          className="relative w-full h-full object-contain"
        />
      </div>
      {game.matchPercent !== undefined && (
        <span className="absolute top-2 left-2 sm:top-4 sm:left-4">
          <ProgressRing key={game.id} value={game.matchPercent} />
        </span>
      )}

      <button
        onClick={() => {
          saveGame(game);
          setSavedTick((t) => t + 1);
        }}
        aria-label={saved ? `${game.title} is saved` : `Save ${game.title}`}
        className="absolute top-2 right-2 sm:top-4 sm:right-4 grid place-items-center w-11 h-11 rounded-xl bg-ink/75 hover:bg-ink"
      >
        <Heart className={`w-5 h-5 ${saved ? "fill-heart text-heart" : "text-white"}`} />
      </button>

      <motion.div
        key={`text-${game.id}`}
        variants={stagger}
        initial="hidden"
        animate="show"
        className="p-5 sm:p-6"
      >
        <motion.div variants={rise} className="flex flex-wrap items-center gap-3 mb-3">
          <a
            href={`https://store.steampowered.com/app/${game.id}`}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-2 rounded-full bg-white px-5 py-2 text-sm font-bold text-ink hover:bg-white/85 no-underline"
          >
            <ExternalLink className="w-4 h-4" /> View on Steam
          </a>
          {game.tags?.slice(0, 3).map((tag) => (
            <span key={tag} className="rounded-full border border-white/30 px-3 py-1 text-xs font-semibold">
              {tag}
            </span>
          ))}
        </motion.div>
        <motion.h2 variants={rise} className="font-display uppercase text-3xl sm:text-5xl leading-[1.05] line-clamp-2 text-balance">
          {game.title}
        </motion.h2>
        <motion.p variants={rise} className="mt-2 text-sm text-white/85 line-clamp-2">{game.reasonRecommended}</motion.p>
      </motion.div>

      {slides.length > 1 && (
        <div className="flex justify-end gap-2 px-5 pb-4 sm:absolute sm:bottom-5 sm:right-5 sm:p-0">
          <button onClick={() => step(-1)} aria-label="Previous game" className={round}>
            <ChevronLeft className="w-5 h-5" />
          </button>
          <button onClick={() => step(1)} aria-label="Next game" className={round}>
            <ChevronRight className="w-5 h-5" />
          </button>
        </div>
      )}
    </section>
  );
}
