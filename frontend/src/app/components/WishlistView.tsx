import React, { useEffect, useState } from "react";
import { Bookmark, Trash2, ExternalLink, Sparkles, Star } from "lucide-react";
import { GameCard, Game } from "./GameCard";
import { AnimatePresence, motion } from "motion/react";

export function WishlistView() {
  const [wishlist, setWishlist] = useState<Game[]>([]);

  const loadWishlist = () => {
    try {
      const stored = localStorage.getItem("saved_wishlist_games");
      if (stored) {
        setWishlist(JSON.parse(stored));
      } else {
        setWishlist([]);
      }
    } catch (_) {
      setWishlist([]);
    }
  };

  useEffect(() => {
    loadWishlist();

    const handleStorage = () => loadWishlist();
    window.addEventListener("wishlist_updated", handleStorage);
    window.addEventListener("storage", handleStorage);

    return () => {
      window.removeEventListener("wishlist_updated", handleStorage);
      window.removeEventListener("storage", handleStorage);
    };
  }, []);

  const handleRemove = (appId: number) => {
    const updated = wishlist.filter((g) => g.id !== appId);
    setWishlist(updated);
    localStorage.setItem("saved_wishlist_games", JSON.stringify(updated));
    window.dispatchEvent(new Event("wishlist_updated"));
  };

  const handleClearAll = () => {
    setWishlist([]);
    localStorage.removeItem("saved_wishlist_games");
    window.dispatchEvent(new Event("wishlist_updated"));
  };

  return (
    <div className="max-w-6xl mx-auto px-6 py-8 space-y-8 text-white">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-raised pb-6">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-3">
            <Bookmark className="w-8 h-8 text-blue-400" />
            Your Wishlist & Saved Games
          </h1>
          <p className="text-gray-400 text-sm mt-1">
            Games you've saved for later. Excluded from recommendations until cleared.
          </p>
        </div>

        {wishlist.length > 0 && (
          <button
            onClick={handleClearAll}
            className="text-xs text-red-400 hover:text-red-300 bg-red-950/40 hover:bg-red-900/60 border border-red-800/40 px-3.5 py-2 rounded transition-colors flex items-center gap-1.5 font-medium"
          >
            <Trash2 className="w-4 h-4" />
            Clear Wishlist
          </button>
        )}
      </div>

      {/* Grid or Empty State */}
      {wishlist.length === 0 ? (
        <div className="text-center py-20 space-y-4 bg-surface/50 border border-dashed border-raised rounded-xl p-10">
          <motion.div animate={{ y: [0, -10, 0] }} transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}>
            <Bookmark className="w-16 h-16 text-gray-600 mx-auto" />
          </motion.div>
          <p className="text-gray-300 text-lg font-medium">Your Wishlist is Empty</p>
          <p className="text-gray-500 text-sm max-w-md mx-auto">
            Click the <strong className="text-gray-300">Bookmark</strong> button on any game card across Recommendations or Discover to save games here.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="text-sm text-gray-400">
            Saved <span className="text-white font-semibold">{wishlist.length}</span> games
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <AnimatePresence mode="popLayout">
            {wishlist.map((game) => (
              <motion.div
                key={game.id}
                layout
                initial={{ opacity: 0.2, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                exit={{ opacity: 0, scale: 0.8 }}
                className="relative group"
              >
                <GameCard game={game} />
                <button
                  onClick={() => handleRemove(game.id)}
                  className="absolute top-2 right-2 z-10 bg-red-600 hover:bg-red-700 text-white p-1.5 rounded-full shadow-lg opacity-0 group-hover:opacity-100 transition-opacity"
                  title="Remove from wishlist"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </motion.div>
            ))}
            </AnimatePresence>
          </div>
        </div>
      )}
    </div>
  );
}
