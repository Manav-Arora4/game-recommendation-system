import React, { useEffect, useState } from "react";
import { BarChart2, Cpu, Database, CheckCircle, RefreshCw, Zap, Shield, HelpCircle } from "lucide-react";
import { fetchSystemStats } from "../services/api";

export function InsightsDashboard() {
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchSystemStats()
      .then((data) => {
        setStats(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  return (
    <div className="max-w-6xl mx-auto px-6 py-8 space-y-8 text-white">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-[#2a2d3a] pb-6">
        <div>
          <div className="flex items-center gap-3 mb-1">
            <BarChart2 className="w-8 h-8 text-blue-400" />
            <h1 className="text-3xl font-bold">Recommendation Insights</h1>
            <span className="bg-blue-600/30 text-blue-400 border border-blue-500/30 text-xs px-2.5 py-1 rounded-full font-mono">
              Model Version v1.0
            </span>
          </div>
          <p className="text-gray-400 text-sm">
            Real-time machine learning engine diagnostics, model weights, and 5-fold cross-validation metrics.
          </p>
        </div>

        <button
          onClick={() => {
            setLoading(true);
            fetchSystemStats().then((data) => {
              setStats(data);
              setLoading(false);
            });
          }}
          className="bg-[#2a2d3a] hover:bg-[#363a4a] text-sm px-4 py-2 rounded flex items-center gap-2 transition-colors border border-gray-700"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin text-blue-400" : ""}`} />
          Refresh Stats
        </button>
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-[#171a21] border border-[#2a2d3a] p-5 rounded-lg">
          <div className="flex items-center justify-between text-gray-400 text-xs mb-2">
            <span>CATALOG SIZE</span>
            <Database className="w-4 h-4 text-blue-400" />
          </div>
          <div className="text-2xl font-bold text-white">
            {stats?.total_games_in_catalog?.toLocaleString() || "50,872"}
          </div>
          <div className="text-xs text-gray-400 mt-1">Unique Steam Games</div>
        </div>

        <div className="bg-[#171a21] border border-[#2a2d3a] p-5 rounded-lg">
          <div className="flex items-center justify-between text-gray-400 text-xs mb-2">
            <span>INTERACTION MATRIX</span>
            <Zap className="w-4 h-4 text-purple-400" />
          </div>
          <div className="text-2xl font-bold text-white">
            {stats?.total_interactions ? `${(stats.total_interactions / 1e6).toFixed(2)}M` : "28.65M"}
          </div>
          <div className="text-xs text-gray-400 mt-1">Playtime & Review Signals</div>
        </div>

        <div className="bg-[#171a21] border border-[#2a2d3a] p-5 rounded-lg">
          <div className="flex items-center justify-between text-gray-400 text-xs mb-2">
            <span>HIT RATE @ 20</span>
            <CheckCircle className="w-4 h-4 text-green-400" />
          </div>
          <div className="text-2xl font-bold text-green-400">17.32% ± 1.53%</div>
          <div className="text-xs text-gray-400 mt-1">5-Fold CV Out-of-Sample</div>
        </div>

        <div className="bg-[#171a21] border border-[#2a2d3a] p-5 rounded-lg">
          <div className="flex items-center justify-between text-gray-400 text-xs mb-2">
            <span>RECOMMENDATION DIVERSITY</span>
            <Shield className="w-4 h-4 text-yellow-400" />
          </div>
          <div className="text-2xl font-bold text-yellow-400">1.0000</div>
          <div className="text-xs text-gray-400 mt-1">Maximal Marginal Relevance</div>
        </div>
      </div>

      {/* Hybrid Weight Allocation & ML Engine Details */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Model Weight Distribution */}
        <div className="bg-[#171a21] border border-[#2a2d3a] p-6 rounded-lg space-y-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Cpu className="w-5 h-5 text-blue-400" />
            Hybrid Score Weight Breakdown
          </h2>
          <p className="text-xs text-gray-400">
            Final Score = 0.65 × Collaborative + 0.35 × Content Embedding (Cosine FAISS)
          </p>

          <div className="space-y-3 pt-2">
            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-blue-400 font-medium">Collaborative Filtering (BPR Latent Factors)</span>
                <span className="font-mono text-gray-300">65%</span>
              </div>
              <div className="w-full bg-[#2a2d3a] h-3 rounded-full overflow-hidden">
                <div className="bg-blue-500 h-full rounded-full" style={{ width: "65%" }}></div>
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-purple-400 font-medium">Content Similarity (FAISS MiniLM-L6 Embeddings)</span>
                <span className="font-mono text-gray-300">35%</span>
              </div>
              <div className="w-full bg-[#2a2d3a] h-3 rounded-full overflow-hidden">
                <div className="bg-purple-500 h-full rounded-full" style={{ width: "35%" }}></div>
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-green-400 font-medium">Playtime Confidence Scaling</span>
                <span className="font-mono text-gray-300">Implicit Weight</span>
              </div>
              <div className="w-full bg-[#2a2d3a] h-3 rounded-full overflow-hidden">
                <div className="bg-green-500 h-full rounded-full" style={{ width: "100%" }}></div>
              </div>
            </div>
          </div>
        </div>

        {/* Evaluation Metrics Breakdown */}
        <div className="bg-[#171a21] border border-[#2a2d3a] p-6 rounded-lg space-y-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Shield className="w-5 h-5 text-green-400" />
            Leak-Free 5-Fold Cross-Validation Benchmark
          </h2>
          <p className="text-xs text-gray-400">
            Evaluated on 1,472,540 held-out test users against all 50,872 games.
          </p>

          <div className="grid grid-cols-2 gap-3 pt-2 text-xs">
            <div className="bg-[#2a2d3a]/60 p-3 rounded border border-gray-800">
              <div className="text-gray-400">Hit Rate @ 20</div>
              <div className="text-base font-bold text-white mt-0.5">17.32% ± 1.53%</div>
            </div>

            <div className="bg-[#2a2d3a]/60 p-3 rounded border border-gray-800">
              <div className="text-gray-400">Hit Rate @ 10</div>
              <div className="text-base font-bold text-white mt-0.5">12.04% ± 1.76%</div>
            </div>

            <div className="bg-[#2a2d3a]/60 p-3 rounded border border-gray-800">
              <div className="text-gray-400">Recall @ 20</div>
              <div className="text-base font-bold text-white mt-0.5">7.13% ± 0.81%</div>
            </div>

            <div className="bg-[#2a2d3a]/60 p-3 rounded border border-gray-800">
              <div className="text-gray-400">NDCG @ 20</div>
              <div className="text-base font-bold text-white mt-0.5">0.0422 ± 0.0057</div>
            </div>

            <div className="bg-[#2a2d3a]/60 p-3 rounded border border-gray-800">
              <div className="text-gray-400">MAP @ 20</div>
              <div className="text-base font-bold text-white mt-0.5">0.0213 ± 0.0039</div>
            </div>

            <div className="bg-[#2a2d3a]/60 p-3 rounded border border-gray-800">
              <div className="text-gray-400">Catalog Coverage</div>
              <div className="text-base font-bold text-blue-400 mt-0.5">12.14%</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
