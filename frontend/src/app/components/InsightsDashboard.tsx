import { useEffect, useState } from "react";
import { motion } from "motion/react";
import { BarChart2, CalendarDays, Database, Sparkles, Tags } from "lucide-react";
import { fetchSystemStats } from "../services/api";
import { NumberTicker, rise, stagger, trackMouse } from "./fx";

interface Stats {
  models_loaded: boolean;
  total_games_in_catalog: number;
  recommendable_games: number;
  unique_tags: number;
  newest_release: string | null;
  uses_player_data: boolean;
  player_weight?: number;
  content_weight: number;
  popularity_weight: number;
}

export function InsightsDashboard() {
  const [stats, setStats] = useState<Stats | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    fetchSystemStats()
      .then((data) => (data?.models_loaded ? setStats(data) : setFailed(true)))
      .catch(() => setFailed(true));
  }, []);

  if (failed) return <p className="py-20 text-center text-dim">The recommender's details could not be loaded.</p>;
  if (!stats) return <p className="py-20 text-center text-dim">Loading…</p>;

  const cards = [
    { label: "Games in the catalog", icon: Database, value: <NumberTicker value={stats.total_games_in_catalog} /> },
    { label: "Can be recommended", icon: Sparkles, value: <NumberTicker value={stats.recommendable_games} /> },
    { label: "Different tags", icon: Tags, value: <NumberTicker value={stats.unique_tags} /> },
    {
      label: "Newest release",
      icon: CalendarDays,
      value: stats.newest_release
        ? new Date(stats.newest_release).toLocaleDateString("en", { month: "short", year: "numeric", timeZone: "UTC" })
        : "Unknown",
    },
  ];
  const signals = [
    ...(stats.uses_player_data ? [{ label: "What people who liked your games also liked", share: stats.player_weight ?? 0 }] : []),
    { label: "How alike the games are (description and tags)", share: stats.content_weight },
    { label: "How popular and well reviewed they are", share: stats.popularity_weight },
  ];

  return (
    <div className="max-w-6xl mx-auto px-2 py-4 space-y-6">
      <h1 className="flex items-center gap-3 text-3xl font-bold">
        <BarChart2 className="w-8 h-8 text-blue-400" />
        How the machine learning works
      </h1>

      <motion.ul variants={stagger} initial="hidden" animate="show" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {cards.map(({ label, icon: Icon, value }) => (
          <motion.li key={label} variants={rise} onMouseMove={trackMouse} className="spotlight rounded-2xl bg-surface p-5">
            <div className="flex items-center justify-between gap-2 text-xs text-dim">
              {label}
              <Icon className="w-4 h-4 text-blue-400" />
            </div>
            <div className="mt-2 text-2xl font-bold">{value}</div>
          </motion.li>
        ))}
      </motion.ul>

      <section className="rounded-2xl bg-surface p-6 space-y-4">
        <h2 className="text-lg font-semibold">What decides your picks</h2>
        {signals.map(({ label, share }) => (
          <div key={label}>
            <div className="mb-1 flex justify-between gap-3 text-sm">
              <span>{label}</span>
              <span className="tabular-nums text-dim">{Math.round(share * 100)}%</span>
            </div>
            <div className="h-3 overflow-hidden rounded-full bg-raised">
              <motion.div
                className="h-full rounded-full bg-brand"
                initial={{ width: 0 }}
                animate={{ width: `${share * 100}%` }}
                transition={{ duration: 0.9 }}
              />
            </div>
          </div>
        ))}
        {stats.uses_player_data && (
          <p className="text-sm text-dim">
            Player data comes from public Steam reviews up to 2022, so every fifth pick is a newer game matched by
            description. In testing, 27% of people had a game they went on to like in their first 20 picks, against 6%
            without player data.
          </p>
        )}
        {!stats.uses_player_data && (
          <p className="text-sm text-dim">
            What other players enjoy is not used yet, and the accuracy of these picks has not been measured.
          </p>
        )}
      </section>
    </div>
  );
}
