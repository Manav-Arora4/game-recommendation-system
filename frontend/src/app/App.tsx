import {
  Search, User, Bell, Menu, Library, Cpu, Sparkles,
  Home, Compass, BarChart2, ChevronRight, Bookmark, EyeOff, Info, Star,
} from "lucide-react";
import { FeaturedCarousel } from "./components/FeaturedCarousel";
import { GameCard, Game } from "./components/GameCard";
import { OnboardingPanel } from "./components/OnboardingPanel";
import { SimplifiedFeatured } from "./components/SimplifiedFeatured";
import { InsightsDashboard } from "./components/InsightsDashboard";
import { SearchCatalog } from "./components/SearchCatalog";
import { SteamLibraryView } from "./components/SteamLibraryView";
import { useState, useEffect } from "react";
import { fetchRecommendations, fetchUserProfile } from "./services/api";

const forYouGames: Game[] = [
  {
    id: 1245620,
    title: "Elden Ring",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/1245620/header.jpg",
    rating: 4.9,
    tags: ["Action", "RPG", "Souls-like"],
    matchPercent: 97,
    confidence: "High",
    reasonRecommended: "Because you played The Witcher 3: Wild Hunt",
  },
  {
    id: 1086940,
    title: "Baldur's Gate 3",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/1086940/header.jpg",
    rating: 4.9,
    tags: ["RPG", "Turn-Based", "Fantasy"],
    matchPercent: 95,
    confidence: "High",
    reasonRecommended: "Top pick for RPG fans",
  },
  {
    id: 1091500,
    title: "Cyberpunk 2077",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/1091500/header.jpg",
    rating: 4.6,
    tags: ["Cyberpunk", "Open World", "Action"],
    matchPercent: 93,
    confidence: "High",
    reasonRecommended: "Matches your open-world playstyle",
  },
  {
    id: 1174180,
    title: "Red Dead Redemption 2",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/1174180/header.jpg",
    rating: 4.8,
    tags: ["Open World", "Story Rich", "Western"],
    matchPercent: 91,
    confidence: "High",
    reasonRecommended: "Top recommendation in your catalog",
  },
  {
    id: 1145360,
    title: "Hades",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/1145360/header.jpg",
    rating: 4.9,
    tags: ["Rogue-like", "Action", "Indie"],
    matchPercent: 88,
    confidence: "High",
    reasonRecommended: "Overwhelmingly Positive on Steam",
  },
  {
    id: 582010,
    title: "Monster Hunter: World",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/582010/header.jpg",
    rating: 4.7,
    tags: ["Action", "Co-op", "Hunting"],
    matchPercent: 85,
    confidence: "Medium",
    reasonRecommended: "Popular with similar players",
  },
];

const trendingGames: Game[] = [
  {
    id: 292030,
    title: "The Witcher 3: Wild Hunt",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/292030/header.jpg",
    rating: 4.9,
    tags: ["RPG", "Open World", "Dark Fantasy"],
    matchPercent: 98,
    confidence: "High",
    reasonRecommended: "Overwhelmingly Positive on Steam",
  },
  {
    id: 271590,
    title: "Grand Theft Auto V",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/271590/header.jpg",
    rating: 4.7,
    tags: ["Open World", "Action", "Multiplayer"],
    matchPercent: 89,
    confidence: "High",
    reasonRecommended: "Trending on Steam",
  },
  {
    id: 730,
    title: "Counter-Strike 2",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/730/header.jpg",
    rating: 4.5,
    tags: ["FPS", "Multiplayer", "Competitive"],
    matchPercent: 91,
    confidence: "High",
    reasonRecommended: "#1 Most Played FPS on Steam",
  },
  {
    id: 1172470,
    title: "Apex Legends",
    image: "https://cdn.cloudflare.steamstatic.com/steam/apps/1172470/header.jpg",
    rating: 4.4,
    tags: ["Battle Royale", "FPS", "Hero Shooter"],
    alreadyOwned: true,
    reasonRecommended: "Owned · 124h played",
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
  const [isFirstTimeUser, setIsFirstTimeUser] = useState(false);
  const [activeNav, setActiveNav] = useState<NavItem>("Home");
  const [liveRecs, setLiveRecs] = useState<Game[]>([]);
  const [userProfile, setUserProfile] = useState<any>(null);
  const [showUserMenu, setShowUserMenu] = useState(false);

  const loadUserData = () => {
    fetchUserProfile()
      .then((user) => {
        setUserProfile(user);
        setIsFirstTimeUser(false);
      })
      .catch(() => {});

    fetchRecommendations(10, true)
      .then((data) => {
        if (data?.recommendations && data.recommendations.length > 0) {
          const formatted: Game[] = data.recommendations.map((r: any) => ({
            id: r.app_id,
            title: r.game?.title || `Game ${r.app_id}`,
            image: r.artwork?.header || `https://cdn.cloudflare.steamstatic.com/steam/apps/${r.app_id}/header.jpg`,
            rating: r.game?.positive_ratio ? r.game.positive_ratio / 20 : 4.8,
            tags: r.game?.tags?.slice(0, 3) || ["RPG", "Action"],
            matchPercent: Math.round(r.match_pct || r.hybrid_score * 100),
            confidence: (r.hybrid_score > 0.8 ? "High" : "Medium") as any,
            reasonRecommended: r.explanation || "Recommended by Hybrid ML Engine",
          }));
          setLiveRecs(formatted);
        }
      })
      .catch((err) => {
        console.warn("Backend recommendations offline, using fallback catalog:", err);
      });
  };

  useEffect(() => {
    // Check if token exists in URL hash/query or localStorage
    const params = new URLSearchParams(window.location.search);
    const token = params.get("token");
    if (token) {
      localStorage.setItem("steam_jwt_token", token);
      window.history.replaceState({}, document.title, window.location.pathname);
    }

    loadUserData();
  }, [isFirstTimeUser]);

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
            <div className="relative">
              <button
                onClick={() => setShowUserMenu(!showUserMenu)}
                className="flex items-center gap-2 hover:bg-[#2a2d3a] bg-[#1a1d29] border border-[#2a2d3a] rounded-full px-3 py-1.5 transition-colors"
              >
                <div className="w-7 h-7 bg-gradient-to-br from-blue-500 to-purple-600 rounded-full flex items-center justify-center">
                  <User className="w-4 h-4 text-white" />
                </div>
                <span className="hidden sm:block text-xs font-medium text-gray-200">
                  Logged in as <span className="text-blue-400 font-semibold">{userProfile?.username || localStorage.getItem("steam_user_id") || "Steam User"}</span>
                </span>
              </button>

              {showUserMenu && (
                <div className="absolute right-0 mt-2 w-56 bg-[#171a21] border border-[#2a2d3a] rounded-lg shadow-xl py-2 z-50">
                  <div className="px-4 py-2.5 text-xs text-gray-400 border-b border-[#2a2d3a]">
                    Logged in as <div className="text-white font-semibold truncate text-sm mt-0.5">{userProfile?.username || localStorage.getItem("steam_user_id") || "Steam User"}</div>
                  </div>
                  <button
                    onClick={() => {
                      localStorage.clear();
                      setUserProfile(null);
                      setIsFirstTimeUser(true);
                      setShowUserMenu(false);
                    }}
                    className="w-full text-left px-4 py-2.5 text-xs text-red-400 hover:bg-[#2a2d3a] transition-colors flex items-center gap-2 font-medium"
                  >
                    Sign Out / Switch Account
                  </button>
                </div>
              )}
            </div>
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
          <OnboardingPanel onComplete={() => { setIsFirstTimeUser(false); loadUserData(); }} />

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

            {activeNav === "Insights" ? (
              <InsightsDashboard />
            ) : activeNav === "Library" ? (
              <SteamLibraryView />
            ) : activeNav === "Search" || activeNav === "Discover" ? (
              <SearchCatalog />
            ) : activeNav === "For You" ? (
              <div className="px-6 py-8 space-y-10">
                <div className="flex items-center justify-between border-b border-[#2a2d3a] pb-4">
                  <div>
                    <h1 className="text-3xl font-bold flex items-center gap-2">
                      <Sparkles className="w-8 h-8 text-blue-400" />
                      For You — Personalized Recommendations
                    </h1>
                    <p className="text-gray-400 text-sm mt-1">
                      Curated recommendations generated by your 65% CF + 35% CB hybrid taste profile.
                    </p>
                  </div>
                </div>

                {/* Made Just For You */}
                <section>
                  <h2 className="text-xl font-semibold mb-4 text-gray-200">Top Personalized Recommendations</h2>
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                    {liveRecs.map((game) => (
                      <GameCard key={game.id} game={game} />
                    ))}
                  </div>
                </section>
              </div>
            ) : (
              <>
                {/* Hero — Recommended For You */}
                <FeaturedCarousel games={liveRecs} />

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
                  {liveRecs.map((game) => (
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
            </>
            )}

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
        </div>
      )}
    </div>
  );
}
