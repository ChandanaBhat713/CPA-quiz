import { Activity, BarChart3, Flame, Sparkles, Target } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import MetricCard from "../components/MetricCard";
import { ErrorState, EmptyState, LoadingState } from "../components/AsyncState";
import { Card } from "../components/ui";
import { fetchStatistics, type Statistics } from "../utils/api";

export default function StatisticsPage() {
  const [stats, setStats] = useState<Statistics | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setStats(await fetchStatistics());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Statistics could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState message="Loading statistics…" />;
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;
  if (!stats) return <EmptyState title="No statistics yet" message="Complete a quiz to start building your learning profile." />;

  const statusEntries = [
    ["Attempted", stats.status_counts?.attempted ?? 0],
    ["Unattempted", stats.status_counts?.unattempted ?? 0],
    ["Incorrect", stats.status_counts?.incorrect ?? 0],
    ["Unattempted or incorrect", stats.status_counts?.unattempted_or_incorrect ?? 0],
  ] as const;
  const needsAttention = stats.status_counts?.unattempted_or_incorrect ?? 0;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Accuracy" value={`${Math.round(stats.accuracy_percent)}%`} detail="Across submitted answers" accent="bg-emerald-400" />
        <MetricCard label="Approved questions" value={String(stats.approved_questions)} detail={`${stats.questions_seen} questions seen`} accent="bg-sky-400" />
        <MetricCard label="Remaining" value={String(stats.questions_remaining)} detail="Approved and unseen" accent="bg-violet-400" />
        <MetricCard label="Attempts" value={String(stats.total_attempts)} detail={`Best score ${Math.round(stats.best_score)}%`} accent="bg-amber-400" />
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
        <Card className="border-white/10 bg-slate-900/70 text-slate-100">
          <div className="flex items-center gap-2 text-emerald-300">
            <BarChart3 size={16} />
            <span className="text-sm font-medium">Question status</span>
          </div>
          <div className="mt-6 space-y-4">
            {statusEntries.map(([label, value]) => (
              <div key={label} className="flex items-center justify-between rounded-2xl border border-white/10 bg-slate-800/70 px-4 py-3">
                <span className="text-slate-300">{label}</span>
                <span className="font-semibold text-white">{value}</span>
              </div>
            ))}
          </div>
        </Card>
        <Card className="border-white/10 bg-slate-900/70 text-slate-100">
          <div className="flex items-center gap-2 text-amber-300">
            <Flame size={16} />
            <span className="text-sm font-medium">Learning signals</span>
          </div>
          <h3 className="mt-4 text-2xl font-semibold">{needsAttention} questions need attention</h3>
          <p className="mt-2 text-sm text-slate-400">Use the status categories to focus your next practice session.</p>
          <div className="mt-6 rounded-2xl border border-white/10 bg-slate-800/70 p-4">
            <div className="flex items-center gap-2 text-emerald-300"><Target size={16} /> Recommended focus</div>
            <p className="mt-2 text-lg font-semibold text-white">Unattempted or incorrect</p>
          </div>
        </Card>
      </div>

      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div className="flex items-center gap-2 text-violet-300"><Sparkles size={16} /> Study guidance</div>
        <p className="mt-3 text-sm text-slate-400">
          {stats.questions_remaining
            ? `You have ${stats.questions_remaining} approved questions remaining. Practice your unattempted or incorrect questions next.`
            : "You have completed the current approved question set. Reset history when you are ready to practice again."}
        </p>
        <div className="mt-6 flex items-center gap-2 text-sky-300"><Activity size={16} /> Average attempt score: {Math.round(stats.average_score)}%</div>
      </Card>
    </div>
  );
}
