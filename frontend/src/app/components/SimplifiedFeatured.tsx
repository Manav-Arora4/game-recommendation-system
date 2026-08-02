import { Cpu, Info, Bookmark } from "lucide-react";

export function SimplifiedFeatured() {
  const featuredGame = {
    title: "Elden Ring",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/1245620/header.jpg",
    description: "Rise, Tarnished, and be guided by grace to brandish the power of the Elden Ring in the Lands Between.",
    matchPercent: 97,
    confidence: "High",
    reason: "Because you played The Witcher 3: Wild Hunt",
  };

  return (
    <div className="relative h-[320px] overflow-hidden rounded-lg group">
      <img src={featuredGame.image} alt={featuredGame.title} className="w-full h-full object-cover" />
      <div className="absolute inset-0 bg-gradient-to-t from-black via-black/60 to-transparent" />

      <div className="absolute bottom-0 left-0 right-0 p-6">
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-2">
              <div className="flex items-center gap-1.5 bg-blue-600/80 text-xs px-2 py-1 rounded">
                <Cpu className="w-3 h-3" />
                {featuredGame.matchPercent}% Match · {featuredGame.confidence} Confidence
              </div>
            </div>
            <h2 className="text-3xl mb-1">{featuredGame.title}</h2>
            <p className="text-gray-300 mb-2 max-w-md text-sm">{featuredGame.description}</p>
            <p className="text-blue-400 text-sm flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-blue-400 inline-block" />
              {featuredGame.reason}
            </p>
          </div>
          <div className="flex flex-col gap-2 ml-4">
            <button className="bg-blue-600 hover:bg-blue-700 px-6 py-3 rounded flex items-center gap-2 transition-colors whitespace-nowrap">
              <Info className="w-4 h-4" />
              View Details
            </button>
            <button className="bg-white/10 hover:bg-white/20 backdrop-blur-sm px-6 py-3 rounded flex items-center gap-2 transition-colors whitespace-nowrap">
              <Bookmark className="w-4 h-4" />
              Save For Later
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
