import { NumberTicker, trackMouse } from "./fx";
import React, { useEffect, useState } from "react";
import { Library, Clock, RefreshCw, Search, Trophy, Play, Star, CheckCircle, AlertCircle, Share2, ChevronLeft, ChevronRight } from "lucide-react";
import { fetchUserLibrary, fetchUserStats, syncLibrary, fetchUserProfile } from "../services/api";
import { SteamImage } from "./SteamImage";
import { ShareTasteProfileModal } from "./ShareTasteProfileModal";

export function SteamLibraryView() {
  const [library, setLibrary] = useState<any[]>([]);
  const [stats, setStats] = useState<any>(null);
  const [userProfile, setUserProfile] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [toast, setToast] = useState<{ type: "success" | "error"; message: string } | null>(null);
  const [showShareModal, setShowShareModal] = useState(false);

  // Pagination state
  const [page, setPage] = useState(1);
  const pageSize = 24;

  const showToast = (type: "success" | "error", message: string) => {
    setToast({ type, message });
    setTimeout(() => setToast(null), 4000);
  };

  const loadData = () => {
    setLoading(true);
    Promise.all([fetchUserLibrary(), fetchUserStats(), fetchUserProfile().catch(() => null)])
      .then(([libData, statsData, profileData]) => {
        if (Array.isArray(libData)) setLibrary(libData);
        if (statsData) setStats(statsData);
        if (profileData) setUserProfile(profileData);
        setLoading(false);
      })
      .catch(() => {
        setLibrary([]);
        setStats(null);
        setLoading(false);
      });
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleSync = () => {
    setSyncing(true);
    syncLibrary()
      .then(() => {
        setSyncing(false);
        Promise.all([fetchUserLibrary(), fetchUserStats()])
          .then(([libData, statsData]) => {
            if (Array.isArray(libData)) {
              setLibrary(libData);
              showToast("success", `Library synced! ${libData.length} games loaded.`);
            }
            if (statsData) setStats(statsData);
            setLoading(false);
          });
      })
      .catch(() => {
        setSyncing(false);
        showToast("error", "Sync failed. Check that your Steam profile is public.");
      });
  };

  const filteredGames = library.filter((g) =>
    (g.title || "").toLowerCase().includes(searchQuery.toLowerCase())
  );

  const totalPages = Math.max(1, Math.ceil(filteredGames.length / pageSize));
  const currentPage = Math.min(page, totalPages);
  const paginatedGames = filteredGames.slice((currentPage - 1) * pageSize, currentPage * pageSize);

  useEffect(() => {
    setPage(1);
  }, [searchQuery]);

  return (
    <div className="max-w-6xl mx-auto px-6 py-8 space-y-8 text-white relative">
      {/* Share Taste Profile Modal */}
      <ShareTasteProfileModal
        isOpen={showShareModal}
        onClose={() => setShowShareModal(false)}
        userProfile={userProfile}
        stats={stats}
        topGames={library}
      />

      {/* Toast notification */}
      {toast && (
        <div className={`fixed top-6 right-6 z-50 flex items-center gap-3 px-5 py-3 rounded-lg shadow-xl text-sm font-medium transition-all ${
          toast.type === "success" ? "bg-green-600" : "bg-red-600"
        }`}>
          {toast.type === "success"
            ? <CheckCircle className="w-4 h-4" />
            : <AlertCircle className="w-4 h-4" />}
          {toast.message}
        </div>
      )}

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between border-b border-raised pb-6 gap-4">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-3">
            <Library className="w-8 h-8 text-blue-400" />
            Steam Library & Analytics
          </h1>
          <p className="text-gray-400 text-sm mt-1">
            Your synced Steam games, playtime metrics, and genre breakdown.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={() => setShowShareModal(true)}
            className="bg-raised hover:bg-line text-white font-medium px-4 py-2.5 rounded flex items-center gap-2 transition-colors text-sm border border-gray-700"
          >
            <Share2 className="w-4 h-4 text-purple-400" />
            Share Profile
          </button>

          <button
            onClick={handleSync}
            disabled={syncing}
            className="bg-brand hover:bg-brand-hover disabled:opacity-60 text-white font-medium px-5 py-2.5 rounded flex items-center gap-2 transition-colors text-sm shadow-lg shadow-blue-900/30"
          >
            <RefreshCw className={`w-4 h-4 ${syncing ? "animate-spin" : ""}`} />
            {syncing ? "Syncing..." : "Sync Library"}
          </button>
        </div>
      </div>

      {/* Library Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-surface border border-raised p-5 rounded-lg">
          <div className="text-xs text-gray-400 mb-1">GAMES OWNED</div>
          <div className="text-2xl font-bold text-white">
            <NumberTicker value={stats?.total_games_owned || library.length} />
          </div>
          <div className="text-xs text-gray-400 mt-1">Synced to Taste Profile</div>
        </div>

        <div className="bg-surface border border-raised p-5 rounded-lg">
          <div className="text-xs text-gray-400 mb-1">TOTAL PLAYTIME</div>
          <div className="text-2xl font-bold text-blue-400">
            <NumberTicker
              value={stats?.total_playtime_hours || Math.round(library.reduce((acc, g) => acc + (g.playtime_forever || 0), 0) / 60)}
              suffix=" hrs"
            />
          </div>
          <div className="text-xs text-gray-400 mt-1">Across all games</div>
        </div>

        <div className="bg-surface border border-raised p-5 rounded-lg">
          <div className="text-xs text-gray-400 mb-1">TOP GENRE</div>
          <div className="text-2xl font-bold text-purple-400">
            {stats?.favorite_genres?.[0] || (library.length > 0 ? "Action/RPG" : "None")}
          </div>
          <div className="text-xs text-gray-400 mt-1">Primary Preference</div>
        </div>

        <div className="bg-surface border border-raised p-5 rounded-lg">
          <div className="text-xs text-gray-400 mb-1">MOST PLAYED</div>
          <div className="text-base font-bold text-green-400 truncate">
            {library[0]?.title || (library.length > 0 ? `Game ${library[0]?.app_id}` : "None")}
          </div>
          <div className="text-xs text-gray-400 mt-1">
            {library[0]?.playtime_forever
              ? `${Math.round(library[0].playtime_forever / 60)} hours`
              : library[0]?.playtime_hours
              ? `${library[0].playtime_hours} hours`
              : "0 hours"}
          </div>
        </div>
      </div>

      {/* Search Bar */}
      <div className="relative">
        <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Filter your Steam library by game title..."
          className="bg-surface border border-raised text-white rounded pl-10 pr-4 py-2.5 w-full focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
        />
      </div>

      {/* Library Grid or Empty State */}
      {loading ? (
        <div className="text-center py-20 text-gray-400">Loading library...</div>
      ) : library.length === 0 ? (
        <div className="text-center py-20 space-y-4">
          <Library className="w-16 h-16 text-gray-600 mx-auto" />
          <p className="text-gray-400 text-lg font-medium">No games synced yet</p>
          <p className="text-gray-500 text-sm">Click "Sync Library" above to import your games and playtime.</p>
        </div>
      ) : (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {paginatedGames.map((game) => (
              <div
                key={game.app_id}
                onMouseMove={trackMouse}
                className="spotlight bg-surface border border-raised rounded-2xl overflow-hidden group transition-transform hover:-translate-y-1"
              >
                <div className="relative h-44 overflow-hidden">
                  <SteamImage
                    appId={game.app_id}
                    artworkType="header"
                    alt={game.title || "Game"}
                    className="w-full h-full object-cover group-hover:scale-105 transition-transform"
                  />
                </div>
                <div className="p-4 space-y-2">
                  <h3 className="font-semibold text-base truncate">{game.title || `Game ${game.app_id}`}</h3>
                  <div className="flex items-center justify-between text-xs text-gray-400">
                    <span className="flex items-center gap-1 text-blue-400">
                      <Clock className="w-3.5 h-3.5" />
                      {Math.round((game.playtime_forever || 0) / 60)} hrs played
                    </span>
                    {game.playtime_2weeks_hours > 0 && (
                      <span className="bg-green-600/30 text-green-400 px-2 py-0.5 rounded text-[10px]">
                        Recent
                      </span>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Library Pagination Controls */}
          <div className="flex items-center justify-between border-t border-raised pt-6">
            <div className="text-sm text-gray-400">
              Showing page <span className="text-white font-semibold">{currentPage}</span> of{" "}
              <span className="text-white font-semibold">{totalPages}</span> ({filteredGames.length} games total)
            </div>

            <div className="flex items-center gap-2">
              <button
                disabled={currentPage <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="bg-raised hover:bg-line disabled:opacity-40 disabled:hover:bg-raised text-sm px-4 py-2 rounded transition-colors flex items-center gap-1"
              >
                <ChevronLeft className="w-4 h-4" /> Previous
              </button>

              <button
                disabled={currentPage >= totalPages}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                className="bg-brand hover:bg-brand-hover disabled:opacity-40 disabled:hover:bg-brand text-sm px-4 py-2 rounded transition-colors flex items-center gap-1"
              >
                Next <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
