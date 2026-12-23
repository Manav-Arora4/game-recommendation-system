import { useState } from "react";
import { Star, Bookmark, Info, CheckCircle, Check, ThumbsUp, EyeOff } from "lucide-react";
import { SteamImage } from "./SteamImage";
import { trackMouse } from "./fx";
import { submitFeedback } from "../services/api";

export interface Game {
  id: number;
  title: string;
  image: string;
  price?: string;
  discount?: number;
  rating?: number;
  tags?: string[];
  matchPercent?: number;
  confidence?: "High" | "Medium" | "Low";
  reasonRecommended?: string;
  alreadyOwned?: boolean;
}

interface GameCardProps {
  game: Game;
  size?: "small" | "medium";
  artworkType?: "header" | "capsule" | "library" | "hero";
  onHide?: (appId: number) => void;
  onMoreLike?: (appId: number) => void;
}

const confidenceColor = {
  High: "text-green-400",
  Medium: "text-yellow-400",
  Low: "text-gray-400",
};

export function GameCard({ game, size = "medium", artworkType = "header", onHide, onMoreLike }: GameCardProps) {
  const [isSaved, setIsSaved] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const handleSave = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (submitting) return;
    setSubmitting(true);
    try {
      await submitFeedback(game.id, "play_later");
    } catch (_) {}

    try {
      const stored = localStorage.getItem("saved_wishlist_games");
      const list: Game[] = stored ? JSON.parse(stored) : [];
      if (!list.some((g) => g.id === game.id)) {
        list.push(game);
        localStorage.setItem("saved_wishlist_games", JSON.stringify(list));
        window.dispatchEvent(new Event("wishlist_updated"));
      }
    } catch (_) {}

    setIsSaved(true);
    setSubmitting(false);
  };

  return (
    <div
      onMouseMove={trackMouse}
      className="spotlight h-full bg-surface rounded-2xl overflow-hidden group cursor-pointer transition-all duration-300 hover:-translate-y-1.5 hover:shadow-xl hover:shadow-black/60"
    >
      <div className="relative aspect-[460/215]">
        <SteamImage
          appId={game.id}
          artworkType="header"
          alt={game.title}
          className="w-full h-full object-contain"
        />
        {game.alreadyOwned && (
          <div className="absolute top-2 right-2 bg-green-700/90 backdrop-blur-sm px-2 py-1 rounded text-xs flex items-center gap-1">
            <CheckCircle className="w-3 h-3" />
            Owned
          </div>
        )}
      </div>
      <div className="p-3">
        {game.matchPercent !== undefined && (
          <span className="mb-2 inline-block rounded-full bg-brand px-2.5 py-0.5 text-xs font-bold">
            {game.matchPercent}% match
          </span>
        )}
        <h3 className={`mb-2 ${size === "small" ? "text-sm" : "text-base"} truncate font-medium`}>
          {game.title}
        </h3>
        {game.tags && (
          <div className="flex gap-1 mb-2 flex-wrap">
            {game.tags.slice(0, 2).map((tag, i) => (
              <span key={i} className="text-xs bg-raised px-2 py-0.5 rounded text-gray-400">
                {tag}
              </span>
            ))}
          </div>
        )}
        <div className="flex items-center justify-between">
          {game.confidence && (
            <span className={`text-xs ${confidenceColor[game.confidence] || "text-blue-400"}`}>
              {game.confidence} confidence
            </span>
          )}
          {game.rating && (
            <div className="flex items-center gap-1 text-yellow-400 text-sm ml-auto">
              <Star className="w-4 h-4" fill="currentColor" />
              <span>{game.rating}</span>
            </div>
          )}
        </div>
        {game.reasonRecommended && (
          <p className="text-xs text-gray-500 mt-1 truncate">{game.reasonRecommended}</p>
        )}
      </div>
      {/* Always visible: touch screens have no hover */}
      {(onMoreLike || onHide) && (
        <div className="flex gap-2 px-3 pb-2">
          {onMoreLike && (
            <button
              onClick={() => onMoreLike(game.id)}
              aria-label={`More games like ${game.title}`}
              className="flex-1 flex items-center justify-center gap-1.5 rounded-full bg-raised hover:bg-line py-1.5 text-xs font-bold"
            >
              <ThumbsUp className="w-3.5 h-3.5" /> More like this
            </button>
          )}
          {onHide && (
            <button
              onClick={() => onHide(game.id)}
              aria-label={`Not interested in ${game.title}`}
              className="flex-1 flex items-center justify-center gap-1.5 rounded-full bg-raised hover:bg-line py-1.5 text-xs font-bold text-dim hover:text-white"
            >
              <EyeOff className="w-3.5 h-3.5" /> Not interested
            </button>
          )}
        </div>
      )}
      <div className="opacity-0 group-hover:opacity-100 focus-within:opacity-100 transition-opacity p-3 pt-0 flex gap-2">
        <a
          href={`https://store.steampowered.com/app/${game.id}`}
          target="_blank"
          rel="noopener noreferrer"
          className="flex-1 bg-brand hover:bg-brand-hover py-2 rounded flex items-center justify-center gap-1 transition-colors text-sm font-medium text-white no-underline"
        >
          <Info className="w-4 h-4" />
          View on Steam
        </a>
        <button
          onClick={handleSave}
          className={`p-2 rounded transition-colors ${
            isSaved ? "bg-green-600 text-white" : "bg-raised hover:bg-line text-gray-300"
          }`}
          title={isSaved ? "Saved to your list" : "Save for later"}
        >
          {isSaved ? <Check className="w-4 h-4 text-white" /> : <Bookmark className="w-4 h-4" />}
        </button>
      </div>
    </div>
  );
}
