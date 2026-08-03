import React, { useState } from "react";
import { Share2, Copy, Check, Sparkles, Trophy, Clock, Cpu, X, Star } from "lucide-react";

interface ShareTasteProfileModalProps {
  isOpen: boolean;
  onClose: () => void;
  userProfile: any;
  stats: any;
  topGames: any[];
}

export function ShareTasteProfileModal({
  isOpen,
  onClose,
  userProfile,
  stats,
  topGames,
}: ShareTasteProfileModalProps) {
  const [copied, setCopied] = useState(false);

  if (!isOpen) return null;

  const username = userProfile?.username || "Steam Gamer";
  const totalGames = stats?.total_games_owned || topGames.length || 0;
  const totalHours = stats?.total_playtime_hours || 0;
  const topGenre = stats?.favorite_genres?.[0] || "Action/RPG";
  const mostPlayed = topGames[0]?.title || "Steam Titles";

  const shareText = `🎮 Recommendation btw — Taste Profile
User: ${username}
Games Owned: ${totalGames} | Playtime: ${totalHours} hrs
Primary Preference: ${topGenre}
Most Played: ${mostPlayed}

Discover AI-powered recommendations tailored to your Steam library!`;

  const handleCopy = () => {
    navigator.clipboard.writeText(shareText);
    setCopied(true);
    setTimeout(() => setCopied(false), 3000);
  };

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/80 backdrop-blur-md animate-fade-in">
      <div className="bg-[#171a21] border border-[#2a2d3a] rounded-xl max-w-lg w-full shadow-2xl overflow-hidden flex flex-col">
        {/* Header */}
        <div className="bg-[#1a1d29] px-6 py-4 border-b border-[#2a2d3a] flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-blue-600/20 rounded-lg flex items-center justify-center border border-blue-500/30">
              <Share2 className="w-5 h-5 text-blue-400" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-white">Share Taste Profile</h2>
              <p className="text-xs text-gray-400">Recommendation btw</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 text-gray-400 hover:text-white bg-[#2a2d3a] hover:bg-[#363a4a] rounded transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Shareable Card Preview */}
        <div className="p-6 space-y-6">
          <div className="bg-gradient-to-br from-blue-950/60 via-[#171a21] to-purple-950/40 p-6 rounded-xl border border-blue-500/30 space-y-5 shadow-inner">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 bg-gradient-to-br from-blue-500 to-purple-600 rounded-full flex items-center justify-center font-bold text-lg text-white">
                  {username.charAt(0).toUpperCase()}
                </div>
                <div>
                  <h3 className="font-bold text-lg text-white">{username}</h3>
                  <div className="flex items-center gap-1.5 text-xs text-blue-400">
                    <Sparkles className="w-3.5 h-3.5" /> AI Recommendation Profile
                  </div>
                </div>
              </div>
              <span className="text-[10px] bg-blue-600/30 border border-blue-500/30 text-blue-300 px-2.5 py-1 rounded-full font-mono">
                Verified Profile
              </span>
            </div>

            <div className="grid grid-cols-2 gap-3 pt-2">
              <div className="bg-[#171a21]/90 p-3 rounded-lg border border-[#2a2d3a]">
                <div className="text-[10px] text-gray-400">TOTAL PLAYTIME</div>
                <div className="text-lg font-bold text-blue-400">{totalHours} hrs</div>
              </div>

              <div className="bg-[#171a21]/90 p-3 rounded-lg border border-[#2a2d3a]">
                <div className="text-[10px] text-gray-400">GAMES OWNED</div>
                <div className="text-lg font-bold text-white">{totalGames}</div>
              </div>

              <div className="bg-[#171a21]/90 p-3 rounded-lg border border-[#2a2d3a]">
                <div className="text-[10px] text-gray-400">TOP GENRE</div>
                <div className="text-sm font-bold text-purple-400 truncate">{topGenre}</div>
              </div>

              <div className="bg-[#171a21]/90 p-3 rounded-lg border border-[#2a2d3a]">
                <div className="text-[10px] text-gray-400">MOST PLAYED</div>
                <div className="text-sm font-bold text-green-400 truncate">{mostPlayed}</div>
              </div>
            </div>

            <div className="pt-2 border-t border-[#2a2d3a]/60 text-[11px] text-gray-400 flex items-center justify-between">
              <span className="flex items-center gap-1">
                <Cpu className="w-3 h-3 text-blue-400" /> Recommendation btw Engine
              </span>
              <span>Hybrid ML Profile</span>
            </div>
          </div>
        </div>

        {/* Footer Actions */}
        <div className="bg-[#1a1d29] px-6 py-4 border-t border-[#2a2d3a] flex items-center justify-between">
          <span className="text-xs text-gray-400">Copy profile summary to clipboard</span>
          <button
            onClick={handleCopy}
            className="bg-blue-600 hover:bg-blue-700 text-white font-medium px-5 py-2.5 rounded-lg text-sm transition-colors flex items-center gap-2 shadow-lg shadow-blue-900/30"
          >
            {copied ? <Check className="w-4 h-4 text-green-300" /> : <Copy className="w-4 h-4" />}
            {copied ? "Copied to Clipboard!" : "Copy Share Link"}
          </button>
        </div>
      </div>
    </div>
  );
}
