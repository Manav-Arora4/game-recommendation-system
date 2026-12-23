import {
  Search, User, Library, Sparkles, Home, BarChart2, ChevronRight, ChevronLeft,
  AlertCircle, ShieldCheck, Heart, LogOut, Gamepad2, RefreshCw,
} from "lucide-react";
import { GameCard, Game } from "./components/GameCard";
import { HomeView } from "./components/HomeView";
import { FavouritesPicker } from "./components/FavouritesPicker";
import { OnboardingPanel } from "./components/OnboardingPanel";
import { SearchCatalog } from "./components/SearchCatalog";
import { SteamLibraryView } from "./components/SteamLibraryView";
import { PrivacyPolicyModal } from "./components/PrivacyPolicyModal";
import { WishlistView } from "./components/WishlistView";
import { WakeUpBanner } from "./components/WakeUpBanner";
import { CardSkeletons, ScrollProgress, rise, stagger } from "./components/fx";
import { MotionConfig, motion } from "motion/react";
import { useState, useEffect, lazy, Suspense } from "react";
import { fetchRecommendations, fetchUserProfile, syncLibrary, fetchTopToday, submitFeedback } from "./services/api";

// The chart library is large, so it only loads with this screen
const InsightsDashboard = lazy(() => import("./components/InsightsDashboard").then((m) => ({ default: m.InsightsDashboard })));

const compact = new Intl.NumberFormat("en", { notation: "compact" });

type NavItem = "Home" | "For You" | "Discover" | "Wishlist" | "Library" | "Insights";

export default function App() {
  const [isFirstTimeUser, setIsFirstTimeUser] = useState(() => !localStorage.getItem("steam_jwt_token"));
  const [activeNav, setActiveNav] = useState<NavItem>("Home");
  const [searchText, setSearchText] = useState("");
  const [submittedSearch, setSubmittedSearch] = useState("");
  const [liveRecs, setLiveRecs] = useState<Game[]>([]);
  const [trendingGames, setTrendingGames] = useState<Game[]>([]);
  const [userProfile, setUserProfile] = useState<any>(null);
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [isSyncing, setIsSyncing] = useState(false);
  const [recsLoading, setRecsLoading] = useState(false);
  const [loginError, setLoginError] = useState<string | null>(null);
  const [recOffset, setRecOffset] = useState(0);
  const [wishlistCount, setWishlistCount] = useState(0);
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
      // Popular picks for an empty library have no seed game, so there is nothing to match
      matchPercent: r.seed_game_id ? Math.round(r.match_pct) : undefined,
      confidence: r.seed_game_id ? ((r.hybrid_score > 0.8 ? "High" : "Medium") as any) : undefined,
      reasonRecommended: r.explanation || "Recommended by Hybrid ML Engine",
    }));
  };

  const loadRecs = (forceRefresh = false, targetOffset?: number) => {
    setRecsLoading(true);
    const newOffset = targetOffset !== undefined ? targetOffset : 0;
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
    fetchTopToday()
      .then((data) => {
        if (data?.results?.length) {
          setTrendingGames(
            data.results.map((g: any) => ({
              id: g.app_id,
              title: g.title,
              image: `https://cdn.cloudflare.steamstatic.com/steam/apps/${g.app_id}/header.jpg`,
              rating: g.positive_ratio / 20,
              tags: g.tags.slice(0, 2),
              reasonRecommended: `${Math.round(g.positive_ratio)}% of ${compact.format(g.user_reviews)} reviews positive`,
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
    loadRecs(false, 0);
    loadTrending();
  };

  const handleLoginComplete = async () => {
    setIsFirstTimeUser(false);
    setActiveNav("Home"); // Always take user to Home page on login
    window.scrollTo(0, 0);
    setIsSyncing(true);
    try {
      await syncLibrary();
    } catch (_) {}
    setIsSyncing(false);
    fetchUserProfile().then(setUserProfile).catch(() => {});
    loadRecs(false, 0); // Always start with Batch 1 (offset 0)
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

  const openTab = (item: NavItem) => {
    setActiveNav(item);
    if (item === "For You") loadRecs(false, 0); // always start at the first batch
  };

  const signOut = () => {
    localStorage.clear();
    setUserProfile(null);
    setLiveRecs([]);
    setShowUserMenu(false);
    setIsFirstTimeUser(true);
  };

  const signedIn = !isFirstTimeUser;
  const isGuest = userProfile?.steam_id?.startsWith("g");
  const tabs: NavItem[] = ["Home", "For You", "Discover"];
  const rail = [
    { item: "Home" as NavItem, Icon: Home },
    { item: "Library" as NavItem, Icon: Library },
    { item: "Insights" as NavItem, Icon: BarChart2 },
    { item: "Wishlist" as NavItem, Icon: Heart },
  ];
  const batch = Math.floor(recOffset / 20) + 1;

  const [feedbackNote, setFeedbackNote] = useState("");

  const hideGame = (appId: number) => {
    const before = liveRecs;
    setLiveRecs(before.filter((g) => g.id !== appId));
    submitFeedback(appId, "not_interested")
      .then(() => setFeedbackNote("Hidden. It will not be recommended again."))
      .catch(() => {
        setLiveRecs(before);
        setFeedbackNote("That could not be saved. Try again.");
      });
  };

  const moreLike = (appId: number) => {
    submitFeedback(appId, "like")
      .then(() => {
        setFeedbackNote("Added to your favourites. Your picks have been updated.");
        loadRecs(true, 0);
      })
      .catch(() => setFeedbackNote("That could not be saved. Try again."));
  };

  return (
    <MotionConfig reducedMotion="user">
    <div className="min-h-screen text-white p-3 pb-20 sm:p-5 lg:pb-5">
      <ScrollProgress />
      <div className="app-backdrop" aria-hidden="true" />
      <WakeUpBanner />
      {showPrivacyModal && (
        <PrivacyPolicyModal
          isOpen={true}
          isReadOnly={true}
          onAccept={() => setShowPrivacyModal(false)}
          onClose={() => setShowPrivacyModal(false)}
        />
      )}

      <div className="mx-auto flex max-w-[1480px] items-start gap-4">
        {signedIn && (
          <nav
            aria-label="Sections"
            className="fixed bottom-3 left-1/2 z-50 flex -translate-x-1/2 gap-1 rounded-full bg-ink/95 p-2 shadow-xl shadow-black/40 lg:sticky lg:top-1/3 lg:bottom-auto lg:left-auto lg:translate-x-0 lg:flex-col lg:bg-ink/85"
          >
            {rail.map(({ item, Icon }) => (
              <button
                key={item}
                onClick={() => openTab(item)}
                aria-label={item === "Wishlist" && wishlistCount ? `Wishlist, ${wishlistCount} saved` : item}
                aria-current={activeNav === item ? "page" : undefined}
                title={item}
                className={`relative grid place-items-center w-11 h-11 rounded-full transition-colors ${
                  activeNav === item ? "" : "text-dim hover:bg-raised hover:text-white"
                }`}
              >
                {activeNav === item && <motion.span layoutId="rail-pill" className="absolute inset-0 rounded-full bg-brand" />}
                <Icon className="relative w-5 h-5" />
                {item === "Wishlist" && wishlistCount > 0 && (
                  <span className="absolute -top-0.5 -right-0.5 min-w-4 rounded-full bg-heart px-1 text-[10px] font-extrabold text-ink">
                    {wishlistCount}
                  </span>
                )}
              </button>
            ))}
          </nav>
        )}

        <div className="min-w-0 flex-1 rounded-[28px] bg-ink/95 p-4 sm:p-6 shadow-2xl shadow-black/40">
          {/* Top bar */}
          <header className="mb-5 flex flex-wrap items-center gap-x-5 gap-y-3">
            {signedIn ? (
              <form
                role="search"
                onSubmit={(e) => {
                  e.preventDefault();
                  setSubmittedSearch(searchText);
                  setActiveNav("Discover");
                }}
                className="relative w-full sm:w-[250px] xl:w-[280px]"
              >
                <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-dim" />
                <input
                  type="search"
                  value={searchText}
                  onChange={(e) => setSearchText(e.target.value)}
                  aria-label="Search games"
                  placeholder="Search games"
                  className="w-full rounded-full bg-raised py-2.5 pl-11 pr-4 text-sm placeholder:text-dim"
                />
              </form>
            ) : (
              <span className="flex items-center gap-2 text-lg font-extrabold">
                <Gamepad2 className="w-7 h-7 text-brand-bright" /> Recommendation btw
              </span>
            )}

            {signedIn && (
              <div className="flex items-center gap-1 sm:gap-2">
                {tabs.map((item) => (
                  <button
                    key={item}
                    onClick={() => openTab(item)}
                    aria-current={activeNav === item ? "page" : undefined}
                    className={`relative rounded-full px-4 sm:px-5 py-2 text-base font-bold transition-colors ${
                      activeNav === item ? "" : "text-dim hover:text-white"
                    }`}
                  >
                    {activeNav === item && <motion.span layoutId="tab-pill" className="absolute inset-0 rounded-full bg-brand" />}
                    <span className="relative">{item}</span>
                  </button>
                ))}
              </div>
            )}

            {signedIn && (
              <div className="relative ml-auto">
                <button
                  onClick={() => setShowUserMenu(!showUserMenu)}
                  aria-expanded={showUserMenu}
                  className="flex items-center gap-2.5 rounded-2xl bg-raised py-1.5 pl-1.5 pr-4 text-left hover:bg-line"
                >
                  {userProfile?.avatar_url ? (
                    <img src={userProfile.avatar_url} alt="" className="w-9 h-9 rounded-full" />
                  ) : (
                    <span className="grid place-items-center w-9 h-9 rounded-full bg-brand">
                      <User className="w-4 h-4" />
                    </span>
                  )}
                  <span className="leading-tight">
                    <span className="block max-w-36 truncate text-sm font-bold">{userProfile?.username ?? "Account"}</span>
                    <span className="block text-xs text-brand-bright">{isGuest ? "Guest" : "Steam"}</span>
                  </span>
                </button>
                {showUserMenu && (
                  <motion.div
                    initial={{ opacity: 0.2, scale: 0.92, y: -6 }}
                    animate={{ opacity: 1, scale: 1, y: 0 }}
                    className="absolute right-0 z-50 mt-2 w-56 origin-top-right rounded-xl bg-raised p-1.5 shadow-xl shadow-black/50"
                  >
                    <button onClick={signOut} className="flex w-full items-center gap-2 rounded-lg px-3 py-2.5 text-sm font-bold hover:bg-line">
                      <LogOut className="w-4 h-4" /> Sign out
                    </button>
                  </motion.div>
                )}
              </div>
            )}
          </header>

          {!signedIn ? (
            <div className="py-2">
              {loginError && (
                <div role="alert" className="max-w-md mx-auto mb-6 bg-red-900/40 rounded-lg p-4 flex items-center gap-3 text-red-200 text-sm">
                  <AlertCircle className="w-5 h-5 text-red-400 shrink-0" />
                  <span>{loginError}</span>
                </div>
              )}
              <OnboardingPanel onComplete={handleLoginComplete} />
            </div>
          ) : (
            <main>
              <motion.div
                key={activeNav}
                initial={{ opacity: 0.15, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
              >
              {(activeNav === "Home" || activeNav === "For You") &&
                !recsLoading && !isSyncing && liveRecs.length > 0 &&
                liveRecs.every((g) => g.matchPercent === undefined) && (
                  <div className="mb-5">
                    <FavouritesPicker onDone={() => loadRecs(true, 0)} />
                  </div>
                )}
              {isSyncing && (
                <div role="status" className="mb-4 flex items-center gap-3 rounded-xl bg-surface px-4 py-3 text-sm text-brand-bright">
                  <RefreshCw className="w-4 h-4 animate-spin" /> Syncing your Steam library…
                </div>
              )}

              {activeNav === "Insights" ? (
                <Suspense fallback={<CardSkeletons count={4} />}>
                  <InsightsDashboard />
                </Suspense>
              ) : activeNav === "Library" ? (
                <SteamLibraryView />
              ) : activeNav === "Wishlist" ? (
                <WishlistView />
              ) : activeNav === "Discover" ? (
                <SearchCatalog key={submittedSearch} initialQuery={submittedSearch} />
              ) : activeNav === "For You" ? (
                <section className="space-y-5">
                  <div className="flex flex-wrap items-center justify-between gap-4">
                    <div>
                      <h1 className="text-2xl font-extrabold">For you</h1>
                      <p className="text-sm text-dim">Picked from your library and playtime, or popular games if none is synced.</p>
                    </div>
                    <div className="flex items-center gap-2 text-sm">
                      <button
                        disabled={recOffset <= 0 || recsLoading}
                        onClick={() => loadRecs(true, Math.max(0, recOffset - 20))}
                        aria-label="Previous batch"
                        className="grid place-items-center w-9 h-9 rounded-full bg-raised hover:bg-line disabled:opacity-40"
                      >
                        <ChevronLeft className="w-4 h-4" />
                      </button>
                      <span className="tabular-nums text-dim">Batch {batch}</span>
                      <button
                        disabled={recsLoading}
                        onClick={() => loadRecs(true, recOffset + 20)}
                        aria-label="Next batch"
                        className="grid place-items-center w-9 h-9 rounded-full bg-brand hover:bg-brand-hover disabled:opacity-40"
                      >
                        <ChevronRight className="w-4 h-4" />
                      </button>
                    </div>
                  </div>

                  <p role="status" className="mb-3 text-sm text-dim empty:hidden">{feedbackNote}</p>

                  {recsLoading || isSyncing ? (
                    <CardSkeletons />
                  ) : liveRecs.length === 0 ? (
                    <div className="py-20 text-center space-y-3">
                      <p className="text-dim">No recommendations yet. Sync your Steam library first.</p>
                      <button onClick={() => setActiveNav("Library")} className="rounded-full bg-brand hover:bg-brand-hover px-5 py-2.5 text-sm font-bold">
                        Go to Library
                      </button>
                    </div>
                  ) : (
                    <motion.div
                      key={batch}
                      variants={stagger}
                      initial="hidden"
                      animate="show"
                      className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4"
                    >
                      {liveRecs.map((game) => (
                        <motion.div key={game.id} variants={rise}>
                          <GameCard game={game} onHide={hideGame} onMoreLike={moreLike} />
                        </motion.div>
                      ))}
                    </motion.div>
                  )}
                </section>
              ) : (
                <HomeView
                  recs={liveRecs}
                  topRated={trendingGames}
                  loading={recsLoading}
                  syncing={isSyncing}
                  onSeeAllRecs={() => openTab("For You")}
                  onSeeLibrary={() => setActiveNav("Library")}
                  onBrowse={() => openTab("Discover")}
                />
              )}
              </motion.div>
            </main>
          )}

          <footer className="mt-8 flex flex-wrap items-center justify-center gap-x-5 gap-y-1 text-xs text-dim">
            <span>Recommendation btw · Not affiliated with Valve Corporation</span>
            <button onClick={() => setShowPrivacyModal(true)} className="flex items-center gap-1 underline hover:text-white">
              <ShieldCheck className="w-3.5 h-3.5" /> Privacy Policy
            </button>
          </footer>
        </div>
      </div>
    </div>
    </MotionConfig>
  );
}
