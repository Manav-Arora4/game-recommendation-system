import {
  Search, User, Bell, Menu, Library, Cpu, Sparkles,
  Home, Compass, BarChart2, ChevronRight, ChevronLeft, AlertCircle, RefreshCw, Star, ShieldCheck, Bookmark,
} from "lucide-react";
import { FeaturedCarousel } from "./components/FeaturedCarousel";
import { GameCard, Game } from "./components/GameCard";
import { OnboardingPanel } from "./components/OnboardingPanel";
import { SimplifiedFeatured } from "./components/SimplifiedFeatured";
import { InsightsDashboard } from "./components/InsightsDashboard";
import { SearchCatalog } from "./components/SearchCatalog";
import { SteamLibraryView } from "./components/SteamLibraryView";
import { PrivacyPolicyModal } from "./components/PrivacyPolicyModal";
import { WishlistView } from "./components/WishlistView";
import { useState, useEffect } from "react";
import { fetchRecommendations, fetchUserProfile, syncLibrary, searchGames } from "./services/api";

const discoverCategories = [
  { label: "Recommended by Genre", icon: "🎭", tag: "Action" },
  { label: "Because You Played", icon: "🎮", tag: "Adventure" },
  { label: "Hidden Gems", icon: "💎", tag: "Indie" },
  { label: "Recently Released", icon: "🆕", tag: "Singleplayer" },
  { label: "Highly Rated RPGs", icon: "⚔️", tag: "RPG" },
  { label: "Popular With Similar Players", icon: "👥", tag: "Strategy" },
  { label: "Indie Picks", icon: "🌱", tag: "Indie" },
  { label: "Multiplayer Hits", icon: "🌐", tag: "Multiplayer" },
];

type NavItem = "Home" | "For You" | "Discover" | "Wishlist" | "Library" | "Insights";

export default function App() {
  const [isFirstTimeUser, setIsFirstTimeUser] = useState(false);
  const [activeNav, setActiveNav] = useState<NavItem>("Home");
  const [selectedTag, setSelectedTag] = useState<string>("");
  const [liveRecs, setLiveRecs] = useState<Game[]>([]);
  const [trendingGames, setTrendingGames] = useState<Game[]>([]);
  const [userProfile, setUserProfile] = useState<any>(null);
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [isSyncing, setIsSyncing] = useState(false);
  const [recsLoading, setRecsLoading] = useState(false);
  const [loginError, setLoginError] = useState<string | null>(null);
  const [recOffset, setRecOffset] = useState(0);
  const [wishlistCount, setWishlistCount] = useState(0);

  // Privacy Policy Acceptance State
  const [isPrivacyAccepted, setIsPrivacyAccepted] = useState<boolean>(() => {
    return localStorage.getItem("privacy_policy_accepted_v1") === "true";
  });
  const [showPrivacyModal, setShowPrivacyModal] = useState(false);

  const updateWishlistCount = () => {
    try {
      const stored = localStorage.getItem("saved_wishlist_games");
      if (stored) {
        setWishlistCount(JSON.parse(stored).length);
      } else {
        setWishlistCount(0);
      }
    } catch (_) {
      setWishlistCount(0);
    }
  };

  useEffect(() => {
    updateWishlistCount();
    window.addEventListener("wishlist_updated", updateWishlistCount);
    return () => window.removeEventListener("wishlist_updated", updateWishlistCount);
  }, []);

  const formatRecs = (data: any): Game[] => {
    if (!data?.recommendations?.length) return [];
    return data.recommendations.map((r: any) => ({
      id: r.app_id,
      title: r.game?.title || `Game ${r.app_id}`,
      image: r.artwork?.header || `https://cdn.cloudflare.steamstatic.com/steam/apps/${r.app_id}/header.jpg`,
      rating: r.game?.positive_ratio ? r.game.positive_ratio / 20 : 4.5,
      tags: r.game?.tags?.slice(0, 3) || [],
      matchPercent: Math.round(r.match_pct || r.hybrid_score * 100),
      confidence: (r.hybrid_score > 0.8 ? "High" : "Medium") as any,
      reasonRecommended: r.explanation || "Recommended by Hybrid ML Engine",
    }));
  };

  const loadRecs = (forceRefresh = false, targetOffset?: number) => {
    setRecsLoading(true);
    const newOffset = targetOffset !== undefined ? targetOffset : (forceRefresh ? recOffset + 20 : recOffset);
    setRecOffset(newOffset);

    fetchRecommendations(20, forceRefresh, newOffset)
      .then((data) => {
        const formatted = formatRecs(data);
        if (formatted.length === 0 && newOffset > 0) {
          setRecOffset(0);
          return fetchRecommendations(20, forceRefresh, 0).then((d) => setLiveRecs(formatRecs(d)));
        }
        setLiveRecs(formatted);
        setRecsLoading(false);
      })
      .catch(() => setRecsLoading(false));
  };

  const loadTrending = () => {
    searchGames({ min_positive_ratio: 88, page_size: 8 })
      .then((data) => {
        if (data?.results?.length) {
          setTrendingGames(
            data.results.map((g: any) => ({
              id: g.app_id,
              title: g.title,
              image: g.artwork?.header || `https://cdn.cloudflare.steamstatic.com/steam/apps/${g.app_id}/header.jpg`,
              rating: g.positive_ratio ? g.positive_ratio / 20 : 4.8,
              tags: g.tags?.slice(0, 2) || ["Top Rated"],
              reasonRecommended: `${Math.round(g.positive_ratio || 90)}% Positive Reviews`,
            }))
          );
        }
      })
      .catch(() => {});
  };

  const loadUserData = () => {
    fetchUserProfile()
      .then((user) => {
        setUserProfile(user);
        setIsFirstTimeUser(false);
        setLoginError(null);
      })
      .catch(() => {
        setUserProfile(null);
        localStorage.removeItem("steam_jwt_token");
        setIsFirstTimeUser(true);
      });
    loadRecs(false);
    loadTrending();
  };

  const handleLoginComplete = async () => {
    setIsFirstTimeUser(false);
    setIsSyncing(true);
    try {
      await syncLibrary();
    } catch (_) {}
    setIsSyncing(false);
    fetchUserProfile().then(setUserProfile).catch(() => {});
    loadRecs(true);
  };

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const hashParams = new URLSearchParams(window.location.hash.replace("#", "?"));
    const token = params.get("token") || hashParams.get("token");
    const error = params.get("error") || hashParams.get("error");

    if (error) {
      setLoginError("Steam login was cancelled or unsuccessful. Please try again.");
      localStorage.removeItem("steam_jwt_token");
      setIsFirstTimeUser(true);
      return;
    }

    if (token) {
      localStorage.setItem("steam_jwt_token", token);
      window.history.replaceState({}, document.title, window.location.pathname);
    }

    loadUserData();
  }, []);

  const Spinner = ({ size = "sm" }: { size?: "sm" | "lg" }) => (
    <svg className={`animate-spin text-blue-400 ${size === "lg" ? "w-10 h-10" : "w-4 h-4"}`} fill="none" viewBox="0 0 24 24">
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8z" />
    </svg>
  );

  return (
    <div className="min-h-screen bg-[#0e1015] text-white relative">
      {/* Mandatory Privacy Policy Modal on site entry */}
      {!isPrivacyAccepted && (
        <PrivacyPolicyModal
          isOpen={true}
          onAccept={() => {
            localStorage.setItem("privacy_policy_accepted_v1", "true");
            setIsPrivacyAccepted(true);
          }}
        />
      )}

      {/* Read-Only Privacy Policy Modal when clicked from footer */}
      {showPrivacyModal && (
        <PrivacyPolicyModal
          isOpen={true}
          isReadOnly={true}
          onAccept={() => setShowPrivacyModal(false)}
          onClose={() => setShowPrivacyModal(false)}
        />
      )}

      {/* Top Navigation */}
      <nav className="bg-[#171a21] border-b border-[#2a2d3a] sticky top-0 z-50">
        <div className="flex items-center justify-between px-6 py-3">
          <div className="flex items-center gap-8">
            <div className="flex items-center gap-2 cursor-pointer" onClick={() => setActiveNav("Home")}>
              <Cpu className="w-8 h-8 text-blue-400" />
              <div>
                <span className="text-xl tracking-tight font-bold">Recommendation</span>
                <span className="text-xl text-blue-400 tracking-tight font-bold"> btw</span>
              </div>
            </div>

            {!isFirstTimeUser && (
              <div className="hidden lg:flex items-center gap-1 text-sm">
                {(["Home", "For You", "Discover", "Wishlist", "Library", "Insights"] as NavItem[]).map((item) => (
                  <button
                    key={item}
                    onClick={() => setActiveNav(item)}
                    className={`flex items-center gap-1.5 px-3 py-2 rounded transition-colors relative ${
                      activeNav === item ? "text-white bg-[#2a2d3a] font-medium" : "text-gray-400 hover:text-white hover:bg-[#2a2d3a]/60"
                    }`}
                  >
                    {item === "Library" && <Library className="w-4 h-4" />}
                    {item === "Insights" && <BarChart2 className="w-4 h-4" />}
                    {item === "For You" && <Sparkles className="w-4 h-4 text-blue-400" />}
                    {item === "Discover" && <Compass className="w-4 h-4" />}
                    {item === "Wishlist" && <Bookmark className="w-4 h-4 text-yellow-400" />}
                    {item === "Home" && <Home className="w-4 h-4" />}
                    {item}
                    {item === "Wishlist" && wishlistCount > 0 && (
                      <span className="bg-yellow-500 text-black font-bold text-[10px] px-1.5 py-0.2 rounded-full ml-1">
                        {wishlistCount}
                      </span>
                    )}
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="flex items-center gap-3">
            {!isFirstTimeUser && (
              <>
                <div className="relative hidden md:block cursor-pointer" onClick={() => setActiveNav("Discover")}>
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input
                    type="text"
                    readOnly
                    placeholder="Search all Steam games..."
                    className="bg-[#2a2d3a] rounded pl-10 pr-4 py-2 w-64 focus:outline-none text-sm text-gray-300 cursor-pointer"
                  />
                </div>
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
                  {userProfile ? (
                    <>Logged in as <span className="text-blue-400 font-semibold">{userProfile.username}</span></>
                  ) : (
                    <span className="text-gray-400">Not Logged In</span>
                  )}
                </span>
              </button>

              {showUserMenu && (
                <div className="absolute right-0 mt-2 w-56 bg-[#171a21] border border-[#2a2d3a] rounded-lg shadow-xl py-2 z-50">
                  <div className="px-4 py-2.5 text-xs text-gray-400 border-b border-[#2a2d3a]">
                    {userProfile ? (
                      <>Logged in as <div className="text-white font-semibold truncate text-sm mt-0.5">{userProfile.username}</div></>
                    ) : (
                      "Not authenticated"
                    )}
                  </div>
                  <button
                    onClick={() => {
                      localStorage.clear();
                      setUserProfile(null);
                      setLiveRecs([]);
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
          </div>
        </div>
      </nav>

      {/* Main Content */}
      {isFirstTimeUser ? (
        <div className="container mx-auto px-6 py-12">
          {loginError && (
            <div className="max-w-md mx-auto mb-6 bg-red-900/40 border border-red-500/50 rounded-lg p-4 flex items-center gap-3 text-red-200 text-sm">
              <AlertCircle className="w-5 h-5 text-red-400 flex-shrink-0" />
              <span>{loginError}</span>
            </div>
          )}

          <div className="text-center mb-8">
            <div className="inline-flex items-center gap-2 bg-blue-600/20 border border-blue-500/30 rounded-full px-4 py-2 mb-4">
              <Cpu className="w-4 h-4 text-blue-400" />
              <span className="text-sm text-blue-400 font-medium">AI-Powered Steam Recommendations</span>
            </div>
          </div>

          <OnboardingPanel onComplete={handleLoginComplete} />

          <div className="mt-12 max-w-4xl mx-auto">
            <h2 className="text-xl text-gray-300 mb-4 font-semibold">How It Works</h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {[
                { icon: "🔗", title: "Sync Steam Library", desc: "We analyze your games, playtime, and preferences to build your taste profile." },
                { icon: "🧠", title: "Discover New Games", desc: "Our hybrid ML engine surfaces games you'll love — not what everyone else plays." },
                { icon: "📊", title: "Recommendation Insights", desc: "Understand why games were recommended and how your taste profile evolves." },
              ].map((s) => (
                <div key={s.title} className="bg-[#1a1d29] hover:bg-[#2a2d3a] p-6 rounded-lg text-left transition-colors border border-transparent hover:border-blue-500/30">
                  <div className="text-3xl mb-3">{s.icon}</div>
                  <h3 className="text-base mb-1 font-medium">{s.title}</h3>
                  <p className="text-sm text-gray-400">{s.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <div className="flex-1 overflow-y-auto">
          {/* Syncing banner */}
          {isSyncing && (
            <div className="bg-blue-900/40 border-b border-blue-500/30 px-6 py-3 flex items-center gap-3 text-sm text-blue-300">
              <Spinner />
              Syncing your Steam library to personalize recommendations…
            </div>
          )}

          {/* ── Router Tabs ── */}
          {activeNav === "Insights" ? (
            <InsightsDashboard />
          ) : activeNav === "Library" ? (
            <SteamLibraryView />
          ) : activeNav === "Wishlist" ? (
            <WishlistView />
          ) : activeNav === "Discover" ? (
            <SearchCatalog initialTag={selectedTag} />
          ) : activeNav === "For You" ? (

            /* ── Dedicated Personalized "For You" Tab ── */
            <div className="px-6 py-8 space-y-10">
              <div className="flex items-center justify-between border-b border-[#2a2d3a] pb-4 flex-wrap gap-4">
                <div>
                  <h1 className="text-3xl font-bold flex items-center gap-2">
                    <Sparkles className="w-8 h-8 text-blue-400" />
                    For You — Personalized Recommendations
                  </h1>
                  <p className="text-gray-400 text-sm mt-1">
                    Generated by your 50% CF + 30% CB + 20% Popularity hybrid model. Use batch arrows or refresh!
                  </p>
                </div>

                {/* Batch Pagination & Refresh Controls */}
                <div className="flex items-center gap-2">
                  <button
                    disabled={recOffset <= 0 || recsLoading}
                    onClick={() => loadRecs(true, Math.max(0, recOffset - 20))}
                    className="bg-[#2a2d3a] hover:bg-[#363a4a] disabled:opacity-40 text-white p-2 rounded transition-colors border border-gray-700"
                    title="Previous Batch"
                  >
                    <ChevronLeft className="w-5 h-5" />
                  </button>

                  <span className="text-xs text-gray-300 font-mono bg-[#171a21] border border-[#2a2d3a] px-3 py-2 rounded">
                    Batch {Math.floor(recOffset / 20) + 1}
                  </span>

                  <button
                    disabled={recsLoading}
                    onClick={() => loadRecs(true, recOffset + 20)}
                    className="bg-[#2a2d3a] hover:bg-[#363a4a] disabled:opacity-40 text-white p-2 rounded transition-colors border border-gray-700"
                    title="Next Batch"
                  >
                    <ChevronRight className="w-5 h-5" />
                  </button>

                  <button
                    onClick={() => loadRecs(true, recOffset + 20)}
                    disabled={recsLoading}
                    className="bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white font-medium text-sm px-4 py-2 rounded flex items-center gap-2 transition-colors shadow-lg shadow-blue-900/30"
                  >
                    <RefreshCw className={`w-4 h-4 ${recsLoading ? "animate-spin" : ""}`} />
                    {recsLoading ? "Generating..." : "Refresh Picks"}
                  </button>
                </div>
              </div>

              {recsLoading || isSyncing ? (
                <div className="text-center py-20 space-y-4">
                  <Spinner size="lg" />
                  <p className="text-gray-400 mt-4">{isSyncing ? "Syncing your library…" : "Generating new game recommendations..."}</p>
                </div>
              ) : liveRecs.length === 0 ? (
                <div className="text-center py-20 space-y-3">
                  <Sparkles className="w-16 h-16 text-gray-600 mx-auto" />
                  <p className="text-gray-400 text-lg font-medium">No recommendations yet</p>
                  <p className="text-gray-500 text-sm">Sync your Steam library first so we can personalize your picks.</p>
                  <button
                    onClick={() => setActiveNav("Library")}
                    className="mt-2 bg-blue-600 hover:bg-blue-700 text-white px-5 py-2.5 rounded text-sm transition-colors"
                  >
                    Go to Library →
                  </button>
                </div>
              ) : (
                <div className="space-y-10">
                  <section>
                    <div className="flex items-center justify-between mb-4">
                      <h2 className="text-xl font-semibold text-gray-200 flex items-center gap-2">
                        Top ML Picks (Batch {Math.floor(recOffset / 20) + 1})
                      </h2>
                      <span className="text-xs text-gray-400">Ranks {recOffset + 1} – {recOffset + liveRecs.length}</span>
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                      {liveRecs.map((game) => (
                        <GameCard key={game.id} game={game} />
                      ))}
                    </div>
                  </section>
                </div>
              )}
            </div>

          ) : (

            /* ── Clean Home Tab ── */
            <>
              <FeaturedCarousel games={liveRecs} />

              <div className="px-6 py-8 space-y-10">
                {/* Insights Banner */}
                <div className="bg-gradient-to-r from-blue-900/30 to-purple-900/30 rounded-lg p-5 border border-blue-500/20 flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 bg-blue-600/20 rounded-full flex items-center justify-center flex-shrink-0">
                      <Cpu className="w-6 h-6 text-blue-400" />
                    </div>
                    <div>
                      <h3 className="text-base mb-0.5 flex items-center gap-2 font-semibold">
                        Recommendation Engine
                        <span className="text-xs bg-green-600/30 text-green-400 px-2 py-0.5 rounded-full border border-green-500/30">Active</span>
                      </h3>
                      <p className="text-sm text-gray-400">Hybrid ML Engine · Personalized using your Steam library & playtime</p>
                    </div>
                  </div>
                  <button
                    onClick={() => setActiveNav("Insights")}
                    className="bg-blue-600 hover:bg-blue-700 px-5 py-2.5 rounded flex items-center gap-2 transition-colors text-sm flex-shrink-0 font-medium"
                  >
                    <BarChart2 className="w-4 h-4" /> View Dashboard
                  </button>
                </div>

                {/* Top Rated & Trending Catalog Hits */}
                <section>
                  <div className="flex items-center justify-between mb-4">
                    <h2 className="text-2xl font-bold flex items-center gap-2">
                      <Star className="w-6 h-6 text-yellow-400 fill-current" />
                      Top Rated Steam Hits
                    </h2>
                    <button onClick={() => { setSelectedTag(""); setActiveNav("Discover"); }} className="text-sm text-gray-400 hover:text-white transition-colors flex items-center gap-1">
                      Browse All <ChevronRight className="w-4 h-4" />
                    </button>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                    {trendingGames.map((game) => (
                      <GameCard key={game.id} game={game} />
                    ))}
                  </div>
                </section>

                {/* Discover Categories (Fully Functional Filter Navigation) */}
                <section>
                  <div className="flex items-center justify-between mb-4">
                    <h2 className="text-2xl font-bold flex items-center gap-2">
                      <Compass className="w-6 h-6 text-gray-400" /> Discover Categories
                    </h2>
                  </div>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {discoverCategories.map((cat) => (
                      <button
                        key={cat.label}
                        onClick={() => {
                          setSelectedTag(cat.tag);
                          setActiveNav("Discover");
                        }}
                        className="bg-[#1a1d29] hover:bg-[#2a2d3a] p-4 rounded-lg text-left transition-all border border-transparent hover:border-blue-500/40 hover:scale-[1.02] flex items-center gap-3 group"
                      >
                        <span className="text-2xl flex-shrink-0 group-hover:scale-110 transition-transform">{cat.icon}</span>
                        <span className="text-sm text-gray-300 font-medium group-hover:text-white transition-colors">{cat.label}</span>
                      </button>
                    ))}
                  </div>
                </section>
              </div>
            </>
          )}

          {/* Footer */}
          <footer className="border-t border-[#2a2d3a] px-6 py-6 text-center text-xs text-gray-600 space-y-2">
            <div className="flex items-center justify-center gap-6 flex-wrap">
              <span className="flex items-center gap-1.5"><Cpu className="w-3.5 h-3.5 text-blue-500" /> Powered by AI</span>
              <span>🎮 Steam Integration</span>
              <span className="flex items-center gap-1.5"><BarChart2 className="w-3.5 h-3.5 text-purple-400" /> Hybrid Recommendation Engine</span>
              <button
                onClick={() => setShowPrivacyModal(true)}
                className="flex items-center gap-1 text-gray-400 hover:text-blue-400 transition-colors underline"
              >
                <ShieldCheck className="w-3.5 h-3.5 text-blue-400" /> Privacy Policy
              </button>
            </div>
            <div className="text-gray-700">Recommendation btw · Not affiliated with Valve Corporation</div>
          </footer>
        </div>
      )}
    </div>
  );
}
