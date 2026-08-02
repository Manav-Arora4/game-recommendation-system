import { useState, useEffect } from "react";
import { ChevronLeft, ChevronRight, Bookmark, EyeOff, Info, Cpu } from "lucide-react";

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

const recommendedGames: RecommendedGame[] = [
  {
    id: 1,
    title: "Dark Realms: Shadow's End",
    image: "https://images.unsplash.com/photo-1698450998458-0bc1045788a1?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxkYXJrJTIwZmFudGFzeSUyMGdhbWUlMjBzY3JlZW5zaG90fGVufDF8fHx8MTc3MDYzNzQ2NHww&ixlib=rb-4.1.0&q=80&w=1080",
    description: "Embark on a dark fantasy adventure through cursed lands",
    matchPercent: 97,
    confidence: "High",
    reasons: ["Because you played Elden Ring", "Matches your RPG preferences", "Players similar to you loved this game"],
    tags: ["RPG", "Dark Fantasy", "Action"],
  },
  {
    id: 2,
    title: "Neon Streets 2077",
    image: "https://images.unsplash.com/photo-1661715328971-83cd2179df82?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxjeWJlcnB1bmslMjBnYW1lJTIwYWN0aW9ufGVufDF8fHx8MTc3MDYzNzQ2NHww&ixlib=rb-4.1.0&q=80&w=1080",
    description: "Explore a dystopian cyberpunk metropolis",
    matchPercent: 93,
    confidence: "High",
    reasons: ["Based on your Cyberpunk 2077 hours", "Trending with similar players", "Matches your action genre interest"],
    tags: ["Cyberpunk", "Action", "Open World"],
  },
  {
    id: 3,
    title: "Cosmic Frontier",
    image: "https://images.unsplash.com/photo-1688407832489-cc9db90773f5?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxzcGFjZSUyMGdhbWUlMjBzY3JlZW5zaG90fGVufDF8fHx8MTc3MDYzNzQ2NXww&ixlib=rb-4.1.0&q=80&w=1080",
    description: "Build your empire among the stars",
    matchPercent: 89,
    confidence: "Medium",
    reasons: ["You enjoy strategy games", "Highly rated among your peer group", "Hidden gem in your playstyle"],
    tags: ["Strategy", "Space", "4X"],
  },
  {
    id: 4,
    title: "Velocity Racer X",
    image: "https://images.unsplash.com/photo-1515687652280-bf0bb698562a?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxyYWNpbmclMjBnYW1lJTIwbmVvbnxlbnwxfHx8fDE3NzA2MzAxNzN8MA&ixlib=rb-4.1.0&q=80&w=1080",
    description: "High-speed racing in futuristic neon cities",
    matchPercent: 84,
    confidence: "Medium",
    reasons: ["Similar to games you rate highly", "Popular with friends you follow", "Matches your competitive playstyle"],
    tags: ["Racing", "Sports", "Multiplayer"],
  },
];

const confidenceBadge = {
  High: "bg-green-600/80 text-green-100",
  Medium: "bg-yellow-600/80 text-yellow-100",
  Low: "bg-gray-600/80 text-gray-200",
};

export function FeaturedCarousel() {
  const [currentSlide, setCurrentSlide] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setCurrentSlide((prev) => (prev + 1) % recommendedGames.length);
    }, 6000);
    return () => clearInterval(timer);
  }, []);

  const goToPrevious = () => setCurrentSlide((prev) => (prev - 1 + recommendedGames.length) % recommendedGames.length);
  const goToNext = () => setCurrentSlide((prev) => (prev + 1) % recommendedGames.length);

  const game = recommendedGames[currentSlide];

  return (
    <div className="relative h-[480px] overflow-hidden group">
      {recommendedGames.map((g, index) => (
        <div
          key={g.id}
          className={`absolute inset-0 transition-opacity duration-700 ${index === currentSlide ? "opacity-100" : "opacity-0"}`}
        >
          <img src={g.image} alt={g.title} className="w-full h-full object-cover" />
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
            <button className="bg-blue-600 hover:bg-blue-700 px-6 py-3 rounded flex items-center gap-2 transition-colors">
              <Info className="w-5 h-5" />
              View Details
            </button>
            <button className="bg-white/10 hover:bg-white/20 backdrop-blur-sm px-4 py-3 rounded flex items-center gap-2 transition-colors">
              <Bookmark className="w-5 h-5" />
              Save For Later
            </button>
            <button className="bg-white/10 hover:bg-white/20 backdrop-blur-sm px-4 py-3 rounded flex items-center gap-2 transition-colors text-gray-300">
              <EyeOff className="w-5 h-5" />
              Not Interested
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
        {recommendedGames.map((_, index) => (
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
