import React, { useEffect, useState } from "react";
import { Search, Filter, Tag, Star, DollarSign, RefreshCw } from "lucide-react";
import { searchGames, fetchTags } from "../services/api";
import { GameCard } from "./GameCard";

interface SearchCatalogProps {
  initialTag?: string;
  initialQuery?: string;
}

export function SearchCatalog({ initialTag = "", initialQuery = "" }: SearchCatalogProps) {
  const [query, setQuery] = useState(initialQuery);
  const [selectedTag, setSelectedTag] = useState<string>(initialTag);
  const [allTags, setAllTags] = useState<string[]>([]);

  useEffect(() => {
    if (initialTag) {
      setSelectedTag(initialTag);
    }
  }, [initialTag]);
  const [minRating, setMinRating] = useState<number>(0);
  const [maxPrice, setMaxPrice] = useState<number>(100);
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [total, setTotal] = useState(50872);
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(24);

  useEffect(() => {
    fetchTags().then((data) => {
      if (data?.tags) setAllTags(data.tags);
    }).catch(() => {});
  }, []);

  const handleSearch = (targetPage: number = page) => {
    setLoading(true);
    searchGames({
      q: query,
      tags: selectedTag ? [selectedTag] : undefined,
      min_positive_ratio: minRating > 0 ? minRating : undefined,
      max_price: maxPrice < 100 ? maxPrice : undefined,
      page: targetPage,
      page_size: pageSize,
    })
      .then((data) => {
        if (data?.results && data.results.length > 0) {
          setResults(data.results);
          setTotal(data.total || 50872);
        }
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    setPage(1);
    handleSearch(1);
  }, [selectedTag, minRating, maxPrice, pageSize]);

  useEffect(() => {
    handleSearch();
  }, [selectedTag, minRating, maxPrice]);

  return (
    <div className="max-w-6xl mx-auto px-6 py-8 space-y-6 text-white">
      <div className="flex items-center justify-between border-b border-raised pb-6">
        <div>
          <h1 className="text-3xl font-bold flex items-center gap-2">
            <Search className="w-8 h-8 text-blue-400" />
            Discover & Search Steam Catalog
          </h1>
          <p className="text-gray-400 text-sm mt-1">
            Search across all 50,872 Steam games with tags, rating filters, and price ranges.
          </p>
        </div>
      </div>

      {/* Search & Filter Bar */}
      <div className="bg-surface border border-raised p-5 rounded-lg space-y-4">
        <div className="flex gap-3">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleSearch()}
              placeholder="Search by title (e.g. Witcher, Elden Ring, Cyberpunk)..."
              className="bg-raised text-white rounded pl-10 pr-4 py-2.5 w-full focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
            />
          </div>
          <button
            onClick={() => handleSearch(1)}
            className="bg-brand hover:bg-brand-hover text-white font-medium px-6 py-2.5 rounded flex items-center gap-2 transition-colors text-sm"
          >
            {loading ? <RefreshCw className="w-4 h-4 animate-spin" /> : "Search"}
          </button>
        </div>

        {/* Filters */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2 border-t border-raised">
          {/* Tag Filter */}
          <div>
            <label className="text-xs text-gray-400 flex items-center gap-1 mb-1">
              <Tag className="w-3.5 h-3.5 text-blue-400" /> Genre / Tag
            </label>
            <select
              value={selectedTag}
              onChange={(e) => setSelectedTag(e.target.value)}
              className="bg-raised text-white rounded px-3 py-2 w-full text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="">All Tags (441 available)</option>
              {allTags.slice(0, 100).map((tag) => (
                <option key={tag} value={tag}>
                  {tag}
                </option>
              ))}
            </select>
          </div>

          {/* Min Rating */}
          <div>
            <label className="text-xs text-gray-400 flex items-center gap-1 mb-1">
              <Star className="w-3.5 h-3.5 text-yellow-400" /> Min Positive Reviews ({minRating}%)
            </label>
            <input
              type="range"
              min="0"
              max="95"
              step="5"
              value={minRating}
              onChange={(e) => setMinRating(Number(e.target.value))}
              className="w-full h-2 bg-raised rounded accent-blue-500 cursor-pointer mt-2"
            />
          </div>

          {/* Max Price */}
          <div>
            <label className="text-xs text-gray-400 flex items-center gap-1 mb-1">
              <DollarSign className="w-3.5 h-3.5 text-green-400" /> Max Price (${maxPrice === 100 ? "Any" : maxPrice})
            </label>
            <input
              type="range"
              min="0"
              max="100"
              step="5"
              value={maxPrice}
              onChange={(e) => setMaxPrice(Number(e.target.value))}
              className="w-full h-2 bg-raised rounded accent-green-500 cursor-pointer mt-2"
            />
          </div>
        </div>
      </div>

      {/* Results Header */}
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-medium text-gray-300">
          {loading ? "Searching..." : `Found ${total.toLocaleString()} games`}
        </h2>
      </div>

      {/* Results Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {results.map((game) => {
          const posRatio = game.positive_ratio ? Math.round(game.positive_ratio) : null;
          return (
            <GameCard
              key={game.app_id}
              artworkType="capsule"
              game={{
                id: game.app_id,
                title: game.title,
                image: game.artwork?.capsule || `https://cdn.cloudflare.steamstatic.com/steam/apps/${game.app_id}/capsule_616x353.jpg`,
                rating: posRatio ? posRatio / 20 : 4.5,
                tags: game.tags || [],
                alreadyOwned: false,
                reasonRecommended: posRatio ? `${posRatio}% Positive Reviews` : game.rating || "Popular on Steam",
              }}
            />
          );
        })}
      </div>

      {/* Pagination Controls */}
      <div className="flex items-center justify-between border-t border-raised pt-6">
        <div className="text-sm text-gray-400">
          Showing page <span className="text-white font-semibold">{page}</span> of{" "}
          <span className="text-white font-semibold">{Math.max(1, Math.ceil(total / pageSize)).toLocaleString()}</span> ({total.toLocaleString()} games total)
        </div>

        <div className="flex items-center gap-2">
          <button
            disabled={page <= 1}
            onClick={() => {
              const newPage = Math.max(1, page - 1);
              setPage(newPage);
              handleSearch(newPage);
            }}
            className="bg-raised hover:bg-line disabled:opacity-40 disabled:hover:bg-raised text-sm px-4 py-2 rounded transition-colors"
          >
            Previous
          </button>

          <button
            disabled={page >= Math.ceil(total / pageSize)}
            onClick={() => {
              const newPage = page + 1;
              setPage(newPage);
              handleSearch(newPage);
            }}
            className="bg-brand hover:bg-brand-hover disabled:opacity-40 disabled:hover:bg-brand text-sm px-4 py-2 rounded transition-colors"
          >
            Next Page
          </button>
        </div>
      </div>
    </div>
  );
}
