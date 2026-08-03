import { useState, useEffect } from "react";
import { ChevronLeft, ChevronRight, Bookmark, Info, Cpu } from "lucide-react";
import { SteamImage } from "./SteamImage";
import { Game } from "./GameCard";

interface RecommendedGame {
  id: number;
  title: string;
  image: string;
  description: string;
  matchPercent: number;
  confidence: "High" | "Medium" | "Low";
  reasons: string[];
  tags: string[];
}

const fallbackRecommendedGames: RecommendedGame[] = [
  {
    id: 1245620,
    title: "Elden Ring",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/1245620/header.jpg",
    description: "Rise, Tarnished, and be guided by grace to brandish the power of the Elden Ring in the Lands Between.",
    matchPercent: 97,
    confidence: "High",
    reasons: ["Because you played The Witcher 3: Wild Hunt", "Matches your Action-RPG preferences", "Overwhelmingly Positive on Steam"],
    tags: ["Action", "RPG", "Souls-like", "Open World"],
  },
  {
    id: 1086940,
    title: "Baldur's Gate 3",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/1086940/header.jpg",
    description: "Gather your party and return to the Forgotten Realms in a tale of fellowship, betrayal, and absolute power.",
    matchPercent: 95,
    confidence: "High",
    reasons: ["Game of the Year winner matching your RPG tastes", "Overwhelmingly Positive on Steam", "Popular among similar players"],
    tags: ["RPG", "Turn-Based Tactical", "Choices Matter", "Fantasy"],
  },
  {
    id: 1091500,
    title: "Cyberpunk 2077",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/1091500/header.jpg",
    description: "An open-world action-adventure RPG set in Night City, a megalopolis obsessed with power, glamour, and body modification.",
    matchPercent: 93,
    confidence: "High",
    reasons: ["Based on your Sci-Fi & RPG hours", "Trending with similar players", "Matches your open-world action interest"],
    tags: ["Cyberpunk", "Open World", "Action", "RPG"],
  },
  {
    id: 1174180,
    title: "Red Dead Redemption 2",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/1174180/header.jpg",
    description: "Winner of over 175 Game of the Year Awards, Red Dead Redemption 2 is an epic tale of honor and loyalty at the dawn of the modern age.",
    matchPercent: 91,
    confidence: "High",
    reasons: ["Because you enjoy deep story-driven adventures", "Overwhelmingly Positive on Steam", "Matches your open-world playstyle"],
    tags: ["Open World", "Story Rich", "Adventure", "Western"],
  },
];

const confidenceBadge = {
  High: "bg-green-600/80 text-green-100",
  Medium: "bg-yellow-600/80 text-yellow-100",
  Low: "bg-gray-600/80 text-gray-200",
};

export function FeaturedCarousel({ games }: FeaturedCarouselProps) {
  const activeList: RecommendedGame[] = (games && games.length > 0)
    ? games.map((g) => ({
        id: g.id,
        title: g.title,
        image: g.image,
        description: g.reasonRecommended || "Recommended by Hybrid ML Engine",
        matchPercent: g.matchPercent || 90,
        confidence: (g.confidence || "High") as any,
        reasons: [g.reasonRecommended || "Top pick based on your library", "Hybrid CF + CB score match"],
        tags: g.tags || ["RPG", "Action"],
      }))
    : fallbackRecommendedGames;

  const [currentSlide, setCurrentSlide] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentSlide((prev) => (prev + 1) % activeList.length);
    }, 6000);
    return () => clearInterval(timer);
  }, [activeList.length]);

  const goToPrevious = () => setCurrentSlide((prev) => (prev - 1 + activeList.length) % activeList.length);
  const goToNext = () => setCurrentSlide((prev) => (prev + 1) % activeList.length);

  const game = activeList[Math.min(currentSlide, activeList.length - 1)] || fallbackRecommendedGames[0];

  return (
    <div className="relative h-[480px] overflow-hidden group">
      {activeList.map((g, index) => (
        <div
          key={g.id}
          className={`absolute inset-0 transition-opacity duration-700 ${index === currentSlide ? "opacity-100" : "opacity-0"}`}
        >
          <SteamImage
            appId={g.id}
            artworkType="hero"
            fallbackUrl={g.image}
            alt={g.title}
            className="w-full h-full object-cover"
          />
          <div className="absolute inset-0 bg-gradient-to-t from-black via-black/50 to-transparent" />
          <div className="absolute inset-0 bg-gradient-to-r from-black/60 to-transparent" />
        </div>
      ))}

      {/* Content */}
      <div className="relative h-full flex items-end">
        <div className="p-12 max-w-2xl">
          {/* AI badge */}
          <div className="flex items-center gap-2 mb-3">
            <div className="flex items-center gap-1.5 bg-blue-600/20 border border-blue-500/40 rounded-full px-3 py-1">
              <Cpu className="w-3.5 h-3.5 text-blue-400" />
              <span className="text-xs text-blue-400">Recommended For You</span>
            </div>
          </div>

          {/* Match % */}
          <div className="flex items-center gap-3 mb-3">
            <span className="text-5xl font-bold text-blue-400">{game.matchPercent}%</span>
            <div>
              <div className="text-sm text-gray-300">Match Score</div>
              <span className={`text-xs px-2 py-0.5 rounded ${confidenceBadge[game.confidence]}`}>
                {game.confidence} Confidence
              </span>
            </div>
          </div>

          <h2 className="text-4xl mb-2">{game.title}</h2>
          <p className="text-gray-300 mb-3">{game.description}</p>

          {/* Tags */}
          <div className="flex gap-2 mb-4">
            {game.tags.map((tag) => (
              <span key={tag} className="text-xs bg-white/10 backdrop-blur-sm px-2 py-1 rounded text-gray-300">
                {tag}
              </span>
            ))}
          </div>

          {/* Recommendation reasons */}
          <div className="mb-5 space-y-1">
            {game.reasons.map((reason, i) => (
              <div key={i} className="flex items-center gap-2 text-sm text-gray-400">
                <div className="w-1.5 h-1.5 rounded-full bg-blue-500 flex-shrink-0" />
                {reason}
              </div>
            ))}
          </div>

          {/* Actions */}
          <div className="flex items-center gap-3">
            <a
              href={`https://store.steampowered.com/app/${game.id}`}
              target="_blank"
              rel="noopener noreferrer"
              className="bg-blue-600 hover:bg-blue-700 px-6 py-3 rounded flex items-center gap-2 transition-colors text-sm font-medium text-white no-underline"
            >
              <Info className="w-5 h-5" />
              View on Steam
            </a>
            <button
              onClick={() => {
                try {
                  const stored = localStorage.getItem("saved_wishlist_games");
                  const list = stored ? JSON.parse(stored) : [];
                  if (!list.some((g: any) => g.id === game.id)) {
                    list.push({
                      id: game.id,
                      title: game.title,
                      image: game.image,
                      rating: game.rating || 4.5,
                      tags: game.tags || [],
                      reasonRecommended: game.reasons?.[0] || "Featured Pick",
                    });
                    localStorage.setItem("saved_wishlist_games", JSON.stringify(list));
                    window.dispatchEvent(new Event("wishlist_updated"));
                  }
                } catch (_) {}
              }}
              className="bg-white/10 hover:bg-white/20 backdrop-blur-sm px-4 py-3 rounded flex items-center gap-2 transition-colors text-sm font-medium"
            >
              <Bookmark className="w-5 h-5" />
              Save For Later
            </button>
          </div>
        </div>
      </div>

      {/* Navigation arrows */}
      <button
        onClick={goToPrevious}
        className="absolute left-4 top-1/2 -translate-y-1/2 z-10 bg-black/60 hover:bg-black/80 rounded-full p-3 transition-all opacity-0 group-hover:opacity-100"
      >
        <ChevronLeft className="w-6 h-6 text-white" />
      </button>
      <button
        onClick={goToNext}
        className="absolute right-4 top-1/2 -translate-y-1/2 z-10 bg-black/60 hover:bg-black/80 rounded-full p-3 transition-all opacity-0 group-hover:opacity-100"
      >
        <ChevronRight className="w-6 h-6 text-white" />
      </button>

      {/* Dots */}
      <div className="absolute bottom-4 right-12 z-10 flex gap-2">
        {activeList.map((_, index) => (
          <button
            key={index}
            onClick={() => setCurrentSlide(index)}
            className={`h-2 rounded-full transition-all ${index === currentSlide ? "bg-blue-400 w-8" : "bg-white/30 w-2"}`}
          />
        ))}
      </div>
    </div>
  );
}
