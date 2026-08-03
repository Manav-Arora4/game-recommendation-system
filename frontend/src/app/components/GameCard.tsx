import { useState } from "react";
import { Star, Bookmark, EyeOff, Info, CheckCircle, Check } from "lucide-react";
import { SteamImage } from "./SteamImage";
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
}

const confidenceColor = {
  High: "text-green-400",
  Medium: "text-yellow-400",
  Low: "text-gray-400",
};

export function GameCard({ game, size = "medium", artworkType = "header", onHide }: GameCardProps) {
  const [isSaved, setIsSaved] = useState(false);
  const [isHidden, setIsHidden] = useState(false);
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

  const handleNotInterested = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (submitting) return;
    setSubmitting(true);
    try {
      await submitFeedback(game.id, "not_interested");
    } catch (_) {}
    setIsHidden(true);
    if (onHide) onHide(game.id);
    setSubmitting(false);
  };

  if (isHidden) return null;

  return (
    <div className="bg-[#1a1d29] rounded overflow-hidden group cursor-pointer transition-all duration-300 hover:scale-[1.02] hover:shadow-lg hover:shadow-blue-900/20">
      <div className={`relative overflow-hidden ${size === "small" ? "h-32" : "h-48"}`}>
        <SteamImage
          appId={game.id}
          artworkType={artworkType}
          fallbackUrl={game.image}
          alt={game.title}
          className="w-full h-full object-cover transition-transform group-hover:scale-110"
        />
        {game.matchPercent !== undefined && (
          <div className="absolute top-2 left-2 bg-blue-600/90 backdrop-blur-sm px-2 py-1 rounded text-sm font-semibold">
            {game.matchPercent}% Match
          </div>
        )}
        {game.alreadyOwned && (
          <div className="absolute top-2 right-2 bg-green-700/90 backdrop-blur-sm px-2 py-1 rounded text-xs flex items-center gap-1">
            <CheckCircle className="w-3 h-3" />
            Owned
          </div>
        )}
      </div>
      <div className="p-3">
        <h3 className={`mb-2 ${size === "small" ? "text-sm" : "text-base"} truncate font-medium`}>
          {game.title}
        </h3>
        {game.tags && (
          <div className="flex gap-1 mb-2 flex-wrap">
            {game.tags.slice(0, 2).map((tag, i) => (
              <span key={i} className="text-xs bg-[#2a2d3a] px-2 py-0.5 rounded text-gray-400">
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
      <div className="opacity-0 group-hover:opacity-100 transition-opacity p-3 pt-0 flex gap-2">
        <button
          onClick={() => window.open(`https://store.steampowered.com/app/${game.id}`, "_blank")}
          className="flex-1 bg-blue-600 hover:bg-blue-700 py-2 rounded flex items-center justify-center gap-1 transition-colors text-sm font-medium"
        >
          <Info className="w-4 h-4" />
          View on Steam
        </button>
        <button
          onClick={handleSave}
          className={`p-2 rounded transition-colors ${
            isSaved ? "bg-green-600 text-white" : "bg-[#2a2d3a] hover:bg-[#363a4a] text-gray-300"
          }`}
          title={isSaved ? "Saved to your list" : "Save for later"}
        >
          {isSaved ? <Check className="w-4 h-4 text-white" /> : <Bookmark className="w-4 h-4" />}
        </button>
        <button
          onClick={handleNotInterested}
          className="p-2 bg-[#2a2d3a] hover:bg-red-900/50 hover:text-red-300 text-gray-400 rounded transition-colors"
          title="Not interested (Hide game)"
        >
          <EyeOff className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}
