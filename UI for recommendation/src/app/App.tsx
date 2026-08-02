import {
  Search, User, Bell, Menu, Library, Cpu, Sparkles,
  Home, Compass, BarChart2, ChevronRight, Bookmark, EyeOff, Info, Star,
} from "lucide-react";
import { FeaturedCarousel } from "./components/FeaturedCarousel";
import { GameCard, Game } from "./components/GameCard";
import { FriendsActivity } from "./components/FriendsActivity";
import { OnboardingPanel } from "./components/OnboardingPanel";
import { SimplifiedFeatured } from "./components/SimplifiedFeatured";
import { useState } from "react";

const forYouGames: Game[] = [
  {
    id: 1,
    title: "Epic Quest Adventures",
    image: "https://images.unsplash.com/photo-1765706729543-348de9e073b1?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxhZHZlbnR1cmUlMjBnYW1lJTIwbGFuZHNjYXBlfGVufDF8fHx8MTc3MDU2NjAyMHww&ixlib=rb-4.1.0&q=80&w=1080",
    rating: 4.8,
    tags: ["Adventure", "RPG"],
    matchPercent: 95,
    confidence: "High",
    reasonRecommended: "Because you played Witcher 3",
  },
  {
    id: 2,
    title: "Tactical Shooter Elite",
    image: "https://images.unsplash.com/photo-1757774636742-0a5dc7e5c07a?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxmcHMlMjBzaG9vdGVyJTIwZ2FtZXxlbnwxfHx8fDE3NzA1Mjc2NzB8MA&ixlib=rb-4.1.0&q=80&w=1080",
    rating: 4.6,
    tags: ["FPS", "Multiplayer"],
    matchPercent: 91,
    confidence: "High",
    reasonRecommended: "Matches your FPS playstyle",
  },
  {
    id: 3,
    title: "Mystic Legends",
    image: "https://images.unsplash.com/photo-1698450998458-0bc1045788a1?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxkYXJrJTIwZmFudGFzeSUyMGdhbWUlMjBzY3JlZW5zaG90fGVufDF8fHx8MTc3MDYzNzQ2NHww&ixlib=rb-4.1.0&q=80&w=1080",
    rating: 4.9,
    tags: ["Fantasy", "Action"],
    matchPercent: 88,
    confidence: "High",
    reasonRecommended: "Top pick for RPG fans",
  },
  {
    id: 4,
    title: "Cyber Strike",
    image: "https://images.unsplash.com/photo-1661715328971-83cd2179df82?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxjeWJlcnB1bmslMjBnYW1lJTIwYWN0aW9ufGVufDF8fHx8MTc3MDYzNzQ2NHww&ixlib=rb-4.1.0&q=80&w=1080",
    rating: 4.5,
    tags: ["Action", "Cyberpunk"],
    matchPercent: 85,
    confidence: "Medium",
    reasonRecommended: "Hidden gem similar to your library",
  },
  {
    id: 5,
    title: "Racing Revolution",
    image: "https://images.unsplash.com/photo-1515687652280-bf0bb698562a?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxyYWNpbmclMjBnYW1lJTIwbmVvbnxlbnwxfHx8fDE3NzA2MzAxNzN8MA&ixlib=rb-4.1.0&q=80&w=1080",
    rating: 4.3,
    tags: ["Racing", "Sports"],
    matchPercent: 79,
    confidence: "Medium",
    reasonRecommended: "Popular with similar players",
  },
  {
    id: 6,
    title: "Space Commander",
    image: "https://images.unsplash.com/photo-1688407832489-cc9db90773f5?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxzcGFjZSUyMGdhbWUlMjBzY3JlZW5zaG90fGVufDF8fHx8MTc3MDYzNzQ2NXww&ixlib=rb-4.1.0&q=80&w=1080",
    rating: 4.7,
    tags: ["Space", "Strategy"],
    matchPercent: 76,
    confidence: "Medium",
    reasonRecommended: "Strategy fans love this",
  },
];

const trendingGames: Game[] = [
  {
    id: 7,
    title: "Medieval Warfare",
    image: "https://images.unsplash.com/photo-1698450998458-0bc1045788a1?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxkYXJrJTIwZmFudGFzeSUyMGdhbWUlMjBzY3JlZW5zaG90fGVufDF8fHx8MTc3MDYzNzQ2NHww&ixlib=rb-4.1.0&q=80&w=1080",
    rating: 4.4,
    tags: ["Strategy", "Historical"],
    matchPercent: 82,
    confidence: "High",
    reasonRecommended: "Overwhelmingly Positive on Steam",
  },
  {
    id: 8,
    title: "Horror Mansion",
    image: "https://images.unsplash.com/photo-1765706729543-348de9e073b1?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxhZHZlbnR1cmUlMjBnYW1lJTIwbGFuZHNjYXBlfGVufDF8fHx8MTc3MDU2NjAyMHww&ixlib=rb-4.1.0&q=80&w=1080",
    rating: 4.2,
    tags: ["Horror", "Survival"],
    matchPercent: 71,
    confidence: "Medium",
    reasonRecommended: "Trending this week",
  },
  {
    id: 9,
    title: "Tactical Shooter Elite",
    image: "https://images.unsplash.com/photo-1757774636742-0a5dc7e5c07a?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxmcHMlMjBzaG9vdGVyJTIwZ2FtZXxlbnwxfHx8fDE3NzA1Mjc2NzB8MA&ixlib=rb-4.1.0&q=80&w=1080",
    rating: 4.6,
    tags: ["FPS", "Competitive"],
    matchPercent: 91,
    confidence: "High",
    reasonRecommended: "Top-rated this month",
  },
  {
    id: 10,
    title: "Cyber Strike",
    image: "https://images.unsplash.com/photo-1661715328971-83cd2179df82?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixid=M3w3Nzg4Nzd8MHwxfHNlYXJjaHwxfHxjeWJlcnB1bmslMjBnYW1lJTIwYWN0aW9ufGVufDF8fHx8MTc3MDYzNzQ2NHww&ixlib=rb-4.1.0&q=80&w=1080",
    rating: 4.5,
    tags: ["Action", "Cyberpunk"],
    alreadyOwned: true,
    reasonRecommended: "Owned · 47h played",
  },
];

const discoverCategories = [
  { label: "Recommended by Genre", icon: "🎭" },
  { label: "Because You Played", icon: "🎮" },
  { label: "Hidden Gems", icon: "💎" },
  { label: "Recently Released", icon: "🆕" },
  { label: "Highly Rated RPGs", icon: "⚔️" },
  { label: "Popular With Similar Players", icon: "👥" },
  { label: "Indie Picks", icon: "🌱" },
  { label: "Multiplayer Hits", icon: "🌐" },
];

type NavItem = "Home" | "For You" | "Discover" | "Library" | "Insights" | "Search" | "Profile";

export default function App() {
  const [isFirstTimeUser, setIsFirstTimeUser] = useState(true);
  const [activeNav, setActiveNav] = useState<NavItem>("Home");

  return (
    <div className="min-h-screen bg-[#0e1015] text-white">
      {/* Top Navigation */}
      <nav className="bg-[#171a21] border-b border-[#2a2d3a] sticky top-0 z-50">
        <div className="flex items-center justify-between px-6 py-3">
          <div className="flex items-center gap-8">
            {/* Brand */}
            <div className="flex items-center gap-2">
              <Cpu className="w-8 h-8 text-blue-400" />
              <div>
                <span className="text-xl tracking-tight">GameSense</span>
                <span className="text-xl text-blue-400 tracking-tight"> AI</span>
              </div>
            </div>

            {/* Nav links */}
            {!isFirstTimeUser && (
              <div className="hidden lg:flex items-center gap-1 text-sm">
                {(["Home", "For You", "Discover", "Library", "Insights"] as NavItem[]).map((item) => (
                  <button
                    key={item}
                    onClick={() => setActiveNav(item)}
                    className={`flex items-center gap-1.5 px-3 py-2 rounded transition-colors ${
                      activeNav === item
                        ? "text-white bg-[#2a2d3a]"
                        : "text-gray-400 hover:text-white hover:bg-[#2a2d3a]/60"
                    }`}
                  >
                    {item === "Library" && <Library className="w-4 h-4" />}
                    {item === "Insights" && <BarChart2 className="w-4 h-4" />}
                    {item === "For You" && <Sparkles className="w-4 h-4" />}
                    {item === "Discover" && <Compass className="w-4 h-4" />}
                    {item === "Home" && <Home className="w-4 h-4" />}
                    {item}
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="flex items-center gap-3">
            {!isFirstTimeUser && (
              <>
                <div className="relative hidden md:block">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input
                    type="text"
                    placeholder="Search all Steam games..."
                    className="bg-[#2a2d3a] rounded pl-10 pr-4 py-2 w-72 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
                  />
                </div>
                <button className="relative p-2 hover:bg-[#2a2d3a] rounded transition-colors">
                  <Bell className="w-5 h-5" />
                  <span className="absolute top-1 right-1 w-2 h-2 bg-blue-500 rounded-full" />
                </button>
              </>
            )}
            <button className="flex items-center gap-2 hover:bg-[#2a2d3a] rounded px-3 py-2 transition-colors">
              <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-purple-600 rounded-full flex items-center justify-center">
                <User className="w-5 h-5" />
              </div>
              <span className="hidden lg:block text-sm">PlayerOne</span>
            </button>
            <button className="lg:hidden p-2 hover:bg-[#2a2d3a] rounded transition-colors">
              <Menu className="w-5 h-5" />
            </button>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      {isFirstTimeUser ? (
        <div className="container mx-auto px-6 py-12">
          {/* Welcome Badge */}
          <div className="text-center mb-8">
            <div className="inline-flex items-center gap-2 bg-blue-600/20 border border-blue-500/30 rounded-full px-4 py-2 mb-4">
              <Cpu className="w-4 h-4 text-blue-400" />
              <span className="text-sm text-blue-400">AI-Powered Steam Recommendations</span>
            </div>
          </div>

          {/* Steam auth / sync panel */}
          <OnboardingPanel onComplete={() => setIsFirstTimeUser(false)} />

          {/* Simplified featured preview */}
          <div className="mt-12 max-w-4xl mx-auto">
            <h2 className="text-xl text-gray-300 mb-4">Top Recommendation Preview</h2>
            <SimplifiedFeatured />
          </div>

          {/* Quick start — recommendation workflow */}
          <div className="mt-12 max-w-4xl mx-auto">
            <h2 className="text-xl text-gray-300 mb-4">How It Works</h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-[#1a1d29] hover:bg-[#2a2d3a] p-6 rounded-lg text-left transition-colors border border-transparent hover:border-blue-500/30">
                <div className="text-3xl mb-3">🔗</div>
                <h3 className="text-base mb-1">Sync Steam Library</h3>
                <p className="text-sm text-gray-400">We analyze your games, playtime, and preferences to build your taste profile.</p>
              </div>
              <div className="bg-[#1a1d29] hover:bg-[#2a2d3a] p-6 rounded-lg text-left transition-colors border border-transparent hover:border-blue-500/30">
                <div className="text-3xl mb-3">🧠</div>
                <h3 className="text-base mb-1">Discover New Games</h3>
                <p className="text-sm text-gray-400">Our hybrid ML engine surfaces games you&apos;ll love — not what everyone else plays.</p>
              </div>
              <div className="bg-[#1a1d29] hover:bg-[#2a2d3a] p-6 rounded-lg text-left transition-colors border border-transparent hover:border-blue-500/30">
                <div className="text-3xl mb-3">📊</div>
                <h3 className="text-base mb-1">Recommendation Insights</h3>
                <p className="text-sm text-gray-400">Understand why games were recommended and how your taste profile evolves.</p>
              </div>
            </div>
          </div>
        </div>
      ) : (
        /* Full Dashboard */
        <div className="flex">
          <div className="flex-1 overflow-y-auto">

            {/* Hero — Recommended For You */}
            <FeaturedCarousel />

            <div className="px-6 py-8 space-y-10">

              {/* AI Insights Banner */}
              <div className="bg-gradient-to-r from-blue-900/30 to-purple-900/30 rounded-lg p-5 border border-blue-500/20 flex items-center justify-between">
                <div className="flex items-center gap-4">
                  <div className="w-12 h-12 bg-blue-600/20 rounded-full flex items-center justify-center flex-shrink-0">
                    <Cpu className="w-6 h-6 text-blue-400" />
                  </div>
                  <div>
                    <h3 className="text-base mb-0.5 flex items-center gap-2">
                      Recommendation Insights
                      <span className="text-xs bg-green-600/30 text-green-400 px-2 py-0.5 rounded-full border border-green-500/30">Live</span>
                    </h3>
                    <p className="text-sm text-gray-400">Hybrid Engine · 94% accuracy · Based on 312 games in your library · Last sync 2h ago</p>
                  </div>
                </div>
                <button
                  onClick={() => setActiveNav("Insights")}
                  className="bg-blue-600 hover:bg-blue-700 px-5 py-2.5 rounded flex items-center gap-2 transition-colors text-sm flex-shrink-0"
                >
                  <BarChart2 className="w-4 h-4" />
                  View Dashboard
                </button>
              </div>

              {/* Made Just For You — horizontal scroll */}
              <section>
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-2xl flex items-center gap-2">
                    <Sparkles className="w-6 h-6 text-blue-400" />
                    Made Just For You
                  </h2>
                  <button className="text-sm text-gray-400 hover:text-white transition-colors flex items-center gap-1">
                    See All <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
                <div className="flex gap-4 overflow-x-auto pb-2 scrollbar-thin scrollbar-thumb-[#2a2d3a]">
                  {forYouGames.map((game) => (
                    <div key={game.id} className="flex-shrink-0 w-52">
                      <GameCard game={game} size="small" />
                    </div>
                  ))}
                </div>
              </section>

              {/* Trending on Steam */}
              <section>
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-2xl">Trending on Steam</h2>
                  <button className="text-sm text-gray-400 hover:text-white transition-colors flex items-center gap-1">
                    See All <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                  {trendingGames.map((game) => (
                    <GameCard key={game.id} game={game} />
                  ))}
                </div>
              </section>

              {/* Discover */}
              <section>
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-2xl flex items-center gap-2">
                    <Compass className="w-6 h-6 text-gray-400" />
                    Discover
                  </h2>
                </div>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {discoverCategories.map((cat) => (
                    <button
                      key={cat.label}
                      className="bg-[#1a1d29] hover:bg-[#2a2d3a] p-4 rounded-lg text-left transition-colors border border-transparent hover:border-blue-500/20 flex items-center gap-3"
                    >
                      <span className="text-2xl flex-shrink-0">{cat.icon}</span>
                      <span className="text-sm text-gray-300">{cat.label}</span>
                    </button>
                  ))}
                </div>
              </section>

              {/* Because You Played — horizontal list */}
              <section className="mb-4">
                <div className="flex items-center justify-between mb-4">
                  <h2 className="text-2xl">Because You Played Elden Ring</h2>
                  <button className="text-sm text-gray-400 hover:text-white transition-colors flex items-center gap-1">
                    See All <ChevronRight className="w-4 h-4" />
                  </button>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {forYouGames.slice(0, 2).map((game) => (
                    <div
                      key={game.id}
                      className="bg-[#1a1d29] rounded overflow-hidden flex gap-4 hover:bg-[#2a2d3a] transition-colors cursor-pointer"
                    >
                      <img src={game.image} alt={game.title} className="w-48 h-32 object-cover flex-shrink-0" />
                      <div className="flex-1 py-3 pr-3 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-xs bg-blue-600/80 px-2 py-0.5 rounded">{game.matchPercent}% Match</span>
                          {game.rating && (
                            <div className="flex items-center gap-1 text-yellow-400 text-xs">
                              <Star className="w-3 h-3" fill="currentColor" />
                              {game.rating}
                            </div>
                          )}
                        </div>
                        <h3 className="mb-1 truncate">{game.title}</h3>
                        <div className="flex gap-2 mb-2 flex-wrap">
                          {game.tags?.map((tag, i) => (
                            <span key={i} className="text-xs bg-[#2a2d3a] px-2 py-0.5 rounded text-gray-400">{tag}</span>
                          ))}
                        </div>
                        <p className="text-xs text-blue-400 truncate">{game.reasonRecommended}</p>
                        <div className="flex gap-2 mt-2">
                          <button className="text-xs bg-blue-600 hover:bg-blue-700 px-3 py-1 rounded flex items-center gap-1 transition-colors">
                            <Info className="w-3 h-3" /> Details
                          </button>
                          <button className="text-xs bg-[#2a2d3a] hover:bg-[#363a4a] px-3 py-1 rounded flex items-center gap-1 transition-colors">
                            <Bookmark className="w-3 h-3" /> Save
                          </button>
                          <button className="text-xs bg-[#2a2d3a] hover:bg-[#363a4a] px-3 py-1 rounded flex items-center gap-1 transition-colors text-gray-400">
                            <EyeOff className="w-3 h-3" /> Hide
                          </button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </section>
            </div>

            {/* Footer */}
            <footer className="border-t border-[#2a2d3a] px-6 py-6 text-center text-xs text-gray-600 space-y-1">
              <div className="flex items-center justify-center gap-6 flex-wrap">
                <span className="flex items-center gap-1.5"><Cpu className="w-3.5 h-3.5 text-blue-500" /> Powered by AI</span>
                <span className="flex items-center gap-1.5">🎮 Steam Integration</span>
                <span className="flex items-center gap-1.5"><BarChart2 className="w-3.5 h-3.5 text-purple-400" /> Hybrid Recommendation Engine</span>
                <span>Personalized using your Steam Library</span>
              </div>
              <div className="text-gray-700">GameSense AI · Not affiliated with Valve Corporation</div>
            </footer>
          </div>

          {/* Friends Activity Sidebar */}
          <div className="hidden xl:block w-80 border-l border-[#2a2d3a] p-4">
            <FriendsActivity />
          </div>
        </div>
      )}
    </div>
  );
}
