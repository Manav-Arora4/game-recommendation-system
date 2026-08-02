import { Cpu, Info, Bookmark } from "lucide-react";

export function SimplifiedFeatured() {
  const featuredGame = {
    title: "Dark Realms: Shadow's End",
    image: "https://images.unsplash.com/photo-1698450998458-0bc1045788a1?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxkYXJrJTIwZmFudGFzeSUyMGdhbWUlMjBzY3JlZW5zaG90fGVufDF8fHx8MTc3MDYzNzQ2NHww&ixlib=rb-4.1.0&q=80&w=1080",
    description: "Embark on an epic dark fantasy adventure through cursed lands",
    matchPercent: 97,
    confidence: "High",
    reason: "Because you played Elden Ring",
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
