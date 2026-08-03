import React from "react";
import { ShieldCheck, Lock, Database, Info, ExternalLink } from "lucide-react";

interface PrivacyPolicyModalProps {
  isOpen: boolean;
  onAccept: () => void;
  isReadOnly?: boolean;
  onClose?: () => void;
}

export function PrivacyPolicyModal({ isOpen, onAccept, isReadOnly = false, onClose }: PrivacyPolicyModalProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-black/80 backdrop-blur-md animate-fade-in">
      <div className="bg-[#171a21] border border-[#2a2d3a] rounded-xl max-w-2xl w-full shadow-2xl overflow-hidden flex flex-col max-h-[90vh]">
        {/* Header */}
        <div className="bg-[#1a1d29] px-6 py-4 border-b border-[#2a2d3a] flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-blue-600/20 rounded-lg flex items-center justify-center border border-blue-500/30">
              <ShieldCheck className="w-6 h-6 text-blue-400" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-white flex items-center gap-2">
                Privacy Policy
              </h2>
              <p className="text-xs text-gray-400">Recommendation btw · Last Updated: August 2026</p>
            </div>
          </div>
          {isReadOnly && onClose && (
            <button
              onClick={onClose}
              className="text-gray-400 hover:text-white text-sm bg-[#2a2d3a] hover:bg-[#363a4a] px-3 py-1.5 rounded transition-colors"
            >
              Close
            </button>
          )}
        </div>

        {/* Content Body */}
        <div className="p-6 overflow-y-auto space-y-6 text-gray-300 text-sm leading-relaxed scrollbar-thin scrollbar-thumb-[#2a2d3a]">
          {/* Introduction */}
          <div className="space-y-3">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Info className="w-4 h-4 text-blue-400" /> Introduction
            </h3>
            <p>Welcome to <strong className="text-white">Recommendation btw</strong>.</p>
            <p>
              <strong className="text-white">Recommendation btw</strong> is an AI-powered Steam game recommendation platform that helps you discover games you'll enjoy based on your Steam library, play history, and gaming preferences. This Privacy Policy explains what information we collect, how we use it, and the choices you have regarding your data.
            </p>
            <p className="text-blue-400 font-medium bg-blue-950/40 border border-blue-800/40 p-3 rounded-lg">
              By using Recommendation btw, you agree to this Privacy Policy.
            </p>
          </div>

          {/* Data Collection & Usage */}
          <div className="space-y-3 pt-3 border-t border-[#2a2d3a]">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Database className="w-4 h-4 text-purple-400" /> Information We Collect & How We Use It
            </h3>
            <ul className="list-disc pl-5 space-y-2 text-xs text-gray-300">
              <li>
                <strong className="text-white">Steam Identifiers:</strong> We process your public Steam ID or vanity profile URL to query Steam Web API services.
              </li>
              <li>
                <strong className="text-white">Library & Playtime Data:</strong> We store your owned game catalog and playtime metrics to compute personalized Collaborative Filtering & Content-Based recommendations.
              </li>
              <li>
                <strong className="text-white">Data Protection:</strong> Your data is used exclusively to generate personalized recommendation insights. We do <strong className="text-white">NOT</strong> sell, trade, or share your data with any third parties.
              </li>
            </ul>
          </div>

          {/* Security & Control */}
          <div className="space-y-3 pt-3 border-t border-[#2a2d3a]">
            <h3 className="text-base font-semibold text-white flex items-center gap-2">
              <Lock className="w-4 h-4 text-green-400" /> Your Control & Data Deletion
            </h3>
            <p className="text-xs text-gray-400">
              You may sign out or reset your session at any time using the user menu. Signing out clears your local access tokens.
            </p>
          </div>

          {/* Steam Attribution */}
          <div className="bg-[#1a1d29] p-3 rounded-lg border border-[#2a2d3a] text-xs text-gray-400 flex items-center justify-between">
            <span>Powered by the Steam Web API. Not affiliated with Valve Corporation.</span>
            <a
              href="https://steamcommunity.com/dev"
              target="_blank"
              rel="noopener noreferrer"
              className="text-blue-400 hover:underline flex items-center gap-1"
            >
              Steam Dev <ExternalLink className="w-3 h-3" />
            </a>
          </div>
        </div>

        {/* Footer Actions */}
        <div className="bg-[#1a1d29] px-6 py-4 border-t border-[#2a2d3a] flex items-center justify-between">
          <span className="text-xs text-gray-400">
            {isReadOnly ? "Viewing policy" : "Please accept terms to continue to the site."}
          </span>
          {!isReadOnly && (
            <button
              onClick={onAccept}
              className="bg-blue-600 hover:bg-blue-700 text-white font-medium px-6 py-2.5 rounded-lg text-sm transition-colors shadow-lg shadow-blue-900/30 flex items-center gap-2"
            >
              <ShieldCheck className="w-4 h-4" />
              Accept & Continue
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
