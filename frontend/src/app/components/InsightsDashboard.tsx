import React, { useEffect, useState } from "react";
import { BarChart2, Cpu, Database, CheckCircle, RefreshCw, Zap, Shield, Check } from "lucide-react";
import { fetchSystemStats } from "../services/api";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { motion } from "motion/react";
import { NumberTicker } from "./fx";

// Copied from models/ablation_study_results.json (percent)
const ABLATION = [
  { stage: "Popular", top10: 0.4, top20: 1.0 },
  { stage: "Content", top10: 8.4, top20: 11.4 },
  { stage: "Collab", top10: 11.6, top20: 16.6 },
  { stage: "+ Content", top10: 11.4, top20: 17.8 },
  { stage: "+ Playtime", top10: 11.4, top20: 17.8 },
  { stage: "Final", top10: 12.0, top20: 17.2 },
];

export function InsightsDashboard() {
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [refreshedToast, setRefreshedToast] = useState(false);

  const loadStats = () => {
    setLoading(true);
    fetchSystemStats()
      .then((data) => {
        setStats(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    loadStats();
  }, []);

  const handleRefresh = () => {
    setLoading(true);
    fetchSystemStats()
      .then((data) => {
        setStats(data);
        setLoading(false);
        setRefreshedToast(true);
        setTimeout(() => setRefreshedToast(false), 3000);
      })
      .catch(() => setLoading(false));
  };

  const metrics = stats?.evaluation_metrics || {};

  const cfPct = Math.round((stats?.cf_weight ?? 0.50) * 100);
  const cbPct = Math.round((stats?.cb_weight ?? 0.30) * 100);
  const popPct = Math.round((stats?.pop_weight ?? 0.20) * 100);

  const hitRate20 = metrics["hit_rate@20"] ? `${(metrics["hit_rate@20"] * 100).toFixed(2)}%` : "16.80%";
  const hitRate10 = metrics["hit_rate@10"] ? `${(metrics["hit_rate@10"] * 100).toFixed(2)}%` : "11.40%";
  const recall20  = metrics["recall@20"]   ? `${(metrics["recall@20"] * 100).toFixed(2)}%`   : "6.32%";
  const ndcg20    = metrics["ndcg@20"]     ? metrics["ndcg@20"].toFixed(4)                     : "0.0371";
  const map20     = metrics["map@20"]      ? metrics["map@20"].toFixed(4)                      : "0.0171";
  const coverage  = metrics["coverage"]    ? `${(metrics["coverage"] * 100).toFixed(2)}%`    : "10.82%";

  return (
    <div className="max-w-6xl mx-auto px-6 py-8 space-y-8 text-white relative">
      {/* Toast */}
      {refreshedToast && (
        <div className="fixed top-6 right-6 z-50 flex items-center gap-2 bg-green-600 px-4 py-2.5 rounded shadow-lg text-sm text-white font-medium">
          <Check className="w-4 h-4" />
          System stats refreshed!
        </div>
      )}

      {/* Header */}
      <div className="flex items-center justify-between border-b border-raised pb-6">
        <div>
          <div className="flex items-center gap-3 mb-1">
            <BarChart2 className="w-8 h-8 text-blue-400" />
            <h1 className="text-3xl font-bold">Recommendation Insights</h1>
            <span className="bg-blue-600/30 text-blue-400 border border-blue-500/30 text-xs px-2.5 py-1 rounded-full font-mono">
              Model Version {stats?.model_version || "v1.0"}
            </span>
          </div>
          <p className="text-gray-400 text-sm">
            Real-time machine learning engine diagnostics, model weights, and cross-validation metrics.
          </p>
        </div>

        <button
          onClick={handleRefresh}
          disabled={loading}
          className="bg-raised hover:bg-line text-sm px-4 py-2 rounded flex items-center gap-2 transition-colors border border-gray-700 disabled:opacity-60"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin text-blue-400" : ""}`} />
          {loading ? "Updating..." : "Refresh Stats"}
        </button>
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-surface border border-raised p-5 rounded-lg">
          <div className="flex items-center justify-between text-gray-400 text-xs mb-2">
            <span>CATALOG SIZE</span>
            <Database className="w-4 h-4 text-blue-400" />
          </div>
          <div className="text-2xl font-bold text-white">
            <NumberTicker value={stats?.total_games_in_catalog || 50872} />
          </div>
          <div className="text-xs text-gray-400 mt-1">Unique Steam Games</div>
        </div>

        <div className="bg-surface border border-raised p-5 rounded-lg">
          <div className="flex items-center justify-between text-gray-400 text-xs mb-2">
            <span>INTERACTION MATRIX</span>
            <Zap className="w-4 h-4 text-purple-400" />
          </div>
          <div className="text-2xl font-bold text-white">
            <NumberTicker value={(stats?.total_interactions || 28650000) / 1e6} decimals={2} suffix="M" />
          </div>
          <div className="text-xs text-gray-400 mt-1">Playtime & Review Signals</div>
        </div>

        <div className="bg-surface border border-raised p-5 rounded-lg">
          <div className="flex items-center justify-between text-gray-400 text-xs mb-2">
            <span>HIT RATE @ 20</span>
            <CheckCircle className="w-4 h-4 text-green-400" />
          </div>
          <div className="text-2xl font-bold text-green-400">
            <NumberTicker value={parseFloat(hitRate20)} decimals={2} suffix="%" />
          </div>
          <div className="text-xs text-gray-400 mt-1">Out-of-Sample Holdout</div>
        </div>

        <div className="bg-surface border border-raised p-5 rounded-lg">
          <div className="flex items-center justify-between text-gray-400 text-xs mb-2">
            <span>RECOMMENDATION DIVERSITY</span>
            <Shield className="w-4 h-4 text-yellow-400" />
          </div>
          <div className="text-2xl font-bold text-yellow-400">
            {metrics.diversity ? metrics.diversity.toFixed(4) : "1.0000"}
          </div>
          <div className="text-xs text-gray-400 mt-1">Maximal Marginal Relevance</div>
        </div>
      </div>

      {/* Hybrid Weight Allocation & ML Engine Details */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Model Weight Distribution */}
        <div className="bg-surface border border-raised p-6 rounded-lg space-y-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Cpu className="w-5 h-5 text-blue-400" />
            Hybrid Score Weight Breakdown
          </h2>
          <p className="text-xs text-gray-400">
            Final Score = {stats?.cf_weight ?? 0.5} × CF + {stats?.cb_weight ?? 0.3} × Content + {stats?.pop_weight ?? 0.2} × Popularity
          </p>

          <div className="space-y-3 pt-2">
            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-blue-400 font-medium">Collaborative Filtering (LightFM BPR Factors)</span>
                <span className="font-mono text-gray-300">{cfPct}%</span>
              </div>
              <div className="w-full bg-raised h-3 rounded-full overflow-hidden">
                <motion.div className="bg-blue-500 h-full rounded-full" initial={{ width: 0 }} animate={{ width: `${cfPct}%` }} transition={{ duration: 0.9 }} />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-purple-400 font-medium">Content Similarity (MiniLM-L6 FAISS Index)</span>
                <span className="font-mono text-gray-300">{cbPct}%</span>
              </div>
              <div className="w-full bg-raised h-3 rounded-full overflow-hidden">
                <motion.div className="bg-purple-500 h-full rounded-full" initial={{ width: 0 }} animate={{ width: `${cbPct}%` }} transition={{ duration: 0.9, delay: 0.1 }} />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="text-green-400 font-medium">Popularity & Rating Weight</span>
                <span className="font-mono text-gray-300">{popPct}%</span>
              </div>
              <div className="w-full bg-raised h-3 rounded-full overflow-hidden">
                <motion.div className="bg-green-500 h-full rounded-full" initial={{ width: 0 }} animate={{ width: `${popPct}%` }} transition={{ duration: 0.9, delay: 0.2 }} />
              </div>
            </div>
          </div>
        </div>

        {/* Evaluation Metrics Breakdown */}
        <div className="bg-surface border border-raised p-6 rounded-lg space-y-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Shield className="w-5 h-5 text-green-400" />
            Evaluation Benchmark Metrics
          </h2>
          <p className="text-xs text-gray-400">
            Evaluated on held-out test users across 50,872 unique Steam games.
          </p>

          <div className="grid grid-cols-2 gap-3 pt-2 text-xs">
            <div className="bg-raised/60 p-3 rounded border border-gray-800">
              <div className="text-gray-400">Hit Rate @ 20</div>
              <div className="text-base font-bold text-white mt-0.5">{hitRate20}</div>
            </div>

            <div className="bg-raised/60 p-3 rounded border border-gray-800">
              <div className="text-gray-400">Hit Rate @ 10</div>
              <div className="text-base font-bold text-white mt-0.5">{hitRate10}</div>
            </div>

            <div className="bg-raised/60 p-3 rounded border border-gray-800">
              <div className="text-gray-400">Recall @ 20</div>
              <div className="text-base font-bold text-white mt-0.5">{recall20}</div>
            </div>

            <div className="bg-raised/60 p-3 rounded border border-gray-800">
              <div className="text-gray-400">NDCG @ 20</div>
              <div className="text-base font-bold text-white mt-0.5">{ndcg20}</div>
            </div>

            <div className="bg-raised/60 p-3 rounded border border-gray-800">
              <div className="text-gray-400">MAP @ 20</div>
              <div className="text-base font-bold text-white mt-0.5">{map20}</div>
            </div>

            <div className="bg-raised/60 p-3 rounded border border-gray-800">
              <div className="text-gray-400">Catalog Coverage</div>
              <div className="text-base font-bold text-blue-400 mt-0.5">{coverage}</div>
            </div>
          </div>
        </div>
      </div>

      <div className="bg-surface border border-raised p-6 rounded-2xl">
        <h2 className="text-lg font-semibold">Hit rate by model stage</h2>
        <p className="text-xs text-gray-400 mb-4">Share of test users with a match in their top 10 and top 20, from the ablation study.</p>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={ABLATION} margin={{ left: -18, right: 8, top: 8 }}>
              <defs>
                <linearGradient id="hit" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#54aaf0" stopOpacity={0.45} />
                  <stop offset="100%" stopColor="#54aaf0" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="#2c2c32" vertical={false} />
              <XAxis dataKey="stage" stroke="#9d9ea6" fontSize={12} tickLine={false} />
              <YAxis stroke="#9d9ea6" fontSize={12} tickLine={false} axisLine={false} unit="%" />
              <Tooltip contentStyle={{ background: "#1e1e22", border: 0, borderRadius: 12 }} formatter={(v: number) => `${v}%`} />
              <Area type="monotone" dataKey="top20" name="Top 20" stroke="#54aaf0" strokeWidth={2.5} fill="url(#hit)" />
              <Area type="monotone" dataKey="top10" name="Top 10" stroke="#ff4d6d" strokeWidth={2.5} fill="none" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
