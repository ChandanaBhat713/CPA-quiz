import { motion } from "framer-motion";
import { Clock3, Trophy } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ErrorState, EmptyState, LoadingState } from "../components/AsyncState";
import { Button, Card } from "../components/ui";
import { fetchAttempts, type QuizAttempt } from "../utils/api";

function duration(seconds: number) {
  const minutes = Math.floor((seconds || 0) / 60);
  return `${minutes} min`;
}

export default function HistoryPage() {
  const navigate = useNavigate();
  const [attempts, setAttempts] = useState<QuizAttempt[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchAttempts();
      setAttempts(result.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "History could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState message="Loading your quiz history…" />;
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;
  if (!attempts.length) {
    return (
      <EmptyState
        title="No quiz attempts yet"
        message="Complete a quiz and your score will appear here."
      />
    );
  }

  return (
    <div className="space-y-6">
      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div>
          <p className="text-sm text-emerald-300">Learning history</p>
          <h2 className="mt-2 text-2xl font-semibold">
            Your recent performance snapshots
          </h2>
        </div>
      </Card>

      <div className="grid gap-4 xl:grid-cols-2">
        {attempts.map((attempt) => {
          const tone = attempt.percentage >= 80 ? "emerald" : attempt.percentage >= 60 ? "amber" : "rose";
          const badge = tone === "emerald" ? "Strong" : tone === "amber" ? "Needs Review" : "Focus";
          return (
            <motion.article
              key={attempt.id}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="rounded-[28px] border border-white/10 bg-slate-900/70 p-6 shadow-xl shadow-black/20"
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="text-sm text-slate-400">Attempt #{attempt.id}</p>
                  <h3 className="mt-2 text-xl font-semibold text-white">
                    {new Date(attempt.created_at).toLocaleString()}
                  </h3>
                </div>
                <div className={`rounded-full px-3 py-1 text-sm ${tone === "emerald" ? "bg-emerald-500/15 text-emerald-300" : tone === "amber" ? "bg-amber-500/15 text-amber-300" : "bg-rose-500/15 text-rose-300"}`}>
                  {badge}
                </div>
              </div>
              <div className="mt-6 grid gap-3 sm:grid-cols-3">
                <div className="rounded-2xl border border-white/10 bg-slate-800/70 p-3">
                  <p className="text-sm text-slate-400">Score</p>
                  <p className="mt-1 text-lg font-semibold text-white">{attempt.score}/{attempt.total_questions}</p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-slate-800/70 p-3">
                  <p className="text-sm text-slate-400">Accuracy</p>
                  <p className="mt-1 text-lg font-semibold text-white">{Math.round(attempt.percentage)}%</p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-slate-800/70 p-3">
                  <p className="text-sm text-slate-400">Duration</p>
                  <p className="mt-1 text-lg font-semibold text-white">{duration(attempt.duration_seconds)}</p>
                </div>
              </div>
              <div className="mt-6 flex flex-wrap gap-3">
                <Button
                  onClick={() => navigate(`/review/${attempt.id}`)}
                  className="border-white/10 bg-white/5 text-slate-200"
                >
                  <Trophy size={14} className="mr-2" /> Review
                </Button>
                <Button
                  onClick={() => navigate("/quiz/setup")}
                  className="border-emerald-500/30 bg-emerald-500/15 text-emerald-200"
                >
                  <Clock3 size={14} className="mr-2" /> Retake
                </Button>
              </div>
            </motion.article>
          );
        })}
      </div>
    </div>
  );
}
