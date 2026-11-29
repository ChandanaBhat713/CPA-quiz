import { motion } from "framer-motion";
import {
  ArrowRight,
  Sparkles,
  Target,
  TrendingUp,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ErrorState, LoadingState } from "../components/AsyncState";
import MetricCard from "../components/MetricCard";
import { Button, Card } from "../components/ui";
import { fetchStatistics, type QuizCategory, type Statistics } from "../utils/api";
import { notify } from "../utils/toast";

const categoryShortcuts: Array<{ value: QuizCategory; label: string; description: string }> = [
  { value: "attempted", label: "Attempted", description: "Seen at least once" },
  { value: "unattempted", label: "Unattempted", description: "Not seen yet" },
  { value: "incorrect", label: "Incorrect", description: "Missed previously" },
  { value: "unattempted_or_incorrect", label: "Unattempted or incorrect", description: "Needs another look" },
];

export default function DashboardPage() {
  const nav = useNavigate();
  const [stats, setStats] = useState<Statistics | null>(null);
  const [statsLoading, setStatsLoading] = useState(true);
  const [statsError, setStatsError] = useState<string | null>(null);

  const loadStats = useCallback(async () => {
    setStatsLoading(true);
    setStatsError(null);
    try {
      setStats(await fetchStatistics());
    } catch (err) {
      setStatsError(err instanceof Error ? err.message : "Dashboard statistics could not be loaded.");
    } finally {
      setStatsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadStats();
  }, [loadStats]);

  const startRandomQuiz = () => {
    nav("/quiz/setup", {
      state: {
        quizTitle: "Random practice quiz",
      },
    });
    notify("Random quiz requested", "info");
  };

  return (
    <div className="space-y-8">
      <motion.section
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        className="overflow-hidden rounded-[32px] border border-white/10 bg-gradient-to-br from-emerald-500 via-emerald-600 to-slate-900 p-8 text-white shadow-2xl shadow-emerald-950/40"
      >
        <div className="flex flex-col gap-8 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-2xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3 py-1 text-sm text-emerald-100">
              <Sparkles size={16} /> Premium prep experience
            </div>
            <h2 className="mt-4 text-3xl font-semibold sm:text-4xl">
              Turn every study session into measurable momentum.
            </h2>
            <p className="mt-4 text-base text-emerald-50/90">
              You are now navigating a complete edtech platform experience with
              richer learning states, analytics, and guided review.
            </p>
          </div>
          <div className="rounded-3xl border border-white/10 bg-white/10 p-5 backdrop-blur">
            <div className="flex items-center gap-3 text-emerald-100">
              <Target size={18} />
              <span className="text-sm">Next milestone</span>
            </div>
            <p className="mt-4 text-3xl font-semibold">82%</p>
            <p className="mt-2 text-sm text-emerald-100/80">
              Goal completion this week
            </p>
          </div>
        </div>
      </motion.section>

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {statsLoading ? <div className="md:col-span-2 xl:col-span-4"><LoadingState message="Loading your progress…" /></div> : null}
        {!statsLoading && statsError ? <div className="md:col-span-2 xl:col-span-4"><ErrorState message={statsError} onRetry={() => void loadStats()} /></div> : null}
        {!statsLoading && !statsError && stats ? [
          { label: "Accuracy", value: `${Math.round(stats.accuracy_percent)}%`, detail: `${stats.total_attempts} attempts` },
          { label: "Approved", value: String(stats.approved_questions), detail: `${stats.questions_seen} seen` },
          { label: "Remaining", value: String(stats.questions_remaining), detail: "Approved and unseen" },
          { label: "Best score", value: `${Math.round(stats.best_score)}%`, detail: "Highest attempt" },
        ].map((item) => <MetricCard key={item.label} label={item.label} value={item.value} detail={item.detail} />) : null}
      </section>

      <section className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
        <Card className="border-white/10 bg-slate-900/70 text-slate-100">
          <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
            <div>
              <p className="text-sm text-slate-400">Continue learning</p>
              <h3 className="mt-1 text-xl font-semibold">Practice by status</h3>
            </div>
            <div className="flex flex-wrap gap-3">
              <Button
                onClick={() =>
                  void loadStats()
                }
                className="border-white/10 bg-white/5 text-slate-200"
              >
                Refresh plan
              </Button>
              <Button
                onClick={startRandomQuiz}
                className="border-emerald-500/30 bg-emerald-500/15 text-emerald-200"
              >
                Random quiz
              </Button>
            </div>
          </div>
          <div className="mt-6 grid gap-3 sm:grid-cols-2">
            {categoryShortcuts.map(({ value, label, description }) => (
              <button
                key={value}
                onClick={() => nav("/quiz/setup", { state: { quizTitle: `${label} questions`, category: value } })}
                className="rounded-2xl border border-white/10 bg-white/5 p-4 text-left transition hover:border-emerald-400/40 hover:bg-emerald-500/10"
              >
                <p className="font-semibold text-white">{label}</p>
                <p className="mt-1 text-sm text-slate-400">{description}</p>
                <p className="mt-3 text-sm text-emerald-300">{stats?.status_counts?.[value] ?? 0} questions</p>
              </button>
            ))}
          </div>
        </Card>

        <Card className="border-white/10 bg-slate-900/70 text-slate-100">
          <div className="flex items-center gap-2 text-emerald-300">
            <TrendingUp size={18} />
            <span className="text-sm font-medium">Study rhythm</span>
          </div>
          <h3 className="mt-4 text-xl font-semibold">This week</h3>
          <div className="mt-6 space-y-4">
            {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map(
              (day, index) => (
                <div key={day} className="flex items-center gap-3">
                  <span className="w-12 text-sm text-slate-400">{day}</span>
                  <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-800">
                    <div
                      className="h-full rounded-full bg-emerald-500"
                      style={{ width: `${45 + index * 7}%` }}
                    />
                  </div>
                </div>
              ),
            )}
          </div>
          <Button onClick={() => nav("/statistics")} className="mt-6 w-full border-white/10 bg-emerald-500/15 text-emerald-300">
            View detailed analytics <ArrowRight size={14} className="ml-2" />
          </Button>
        </Card>
      </section>
    </div>
  );
}
