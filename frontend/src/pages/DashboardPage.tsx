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
import { fetchAttempts, fetchStatistics, type QuizAttempt, type QuizCategory, type Statistics } from "../utils/api";
import { notify } from "../utils/toast";

const categoryShortcuts: Array<{ value: QuizCategory; label: string; description: string }> = [
  { value: "attempted", label: "Attempted", description: "Seen at least once" },
  { value: "unattempted", label: "Unattempted", description: "Not seen yet" },
  { value: "incorrect", label: "Incorrect", description: "Missed previously" },
  { value: "unattempted_or_incorrect", label: "Unattempted or incorrect", description: "Needs another look" },
];

type StudyDay = {
  key: string;
  label: string;
  attempts: number;
  questions: number;
};

function dateKey(date: Date) {
  return [date.getFullYear(), date.getMonth() + 1, date.getDate()]
    .map((part, index) => (index === 0 ? String(part) : String(part).padStart(2, "0")))
    .join("-");
}

function buildStudyRhythm(attempts: QuizAttempt[]): StudyDay[] {
  const today = new Date();
  return Array.from({ length: 7 }, (_, index) => {
    const date = new Date(today);
    date.setHours(0, 0, 0, 0);
    date.setDate(today.getDate() - (6 - index));
    const key = dateKey(date);
    const dayAttempts = attempts.filter((attempt) => {
      const createdAt = new Date(attempt.created_at);
      return !Number.isNaN(createdAt.getTime()) && dateKey(createdAt) === key;
    });
    return {
      key,
      label: date.toLocaleDateString(undefined, { weekday: "short" }),
      attempts: dayAttempts.length,
      questions: dayAttempts.reduce((total, attempt) => total + (attempt.total_questions || 0), 0),
    };
  });
}

export default function DashboardPage() {
  const nav = useNavigate();
  const [stats, setStats] = useState<Statistics | null>(null);
  const [attempts, setAttempts] = useState<QuizAttempt[]>([]);
  const [statsLoading, setStatsLoading] = useState(true);
  const [statsError, setStatsError] = useState<string | null>(null);
  const [activityError, setActivityError] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    setStatsLoading(true);
    setStatsError(null);
    setActivityError(null);
    try {
      const [statsResult, attemptsResult] = await Promise.allSettled([
        fetchStatistics(),
        fetchAttempts(),
      ]);
      if (statsResult.status === "rejected") throw statsResult.reason;
      setStats(statsResult.value);
      if (attemptsResult.status === "fulfilled") {
        setAttempts(attemptsResult.value.items);
      } else {
        setActivityError("Recent activity could not be loaded.");
      }
    } catch (err) {
      setStatsError(err instanceof Error ? err.message : "Dashboard statistics could not be loaded.");
    } finally {
      setStatsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const startRandomQuiz = () => {
    nav("/quiz/setup", {
      state: {
        quizTitle: "Random practice quiz",
      },
    });
    notify("Choose your quiz settings to begin.", "info");
  };

  const studyRhythm = buildStudyRhythm(attempts);
  const maxDailyAttempts = Math.max(1, ...studyRhythm.map((day) => day.attempts));
  const totalRecentAttempts = studyRhythm.reduce((total, day) => total + day.attempts, 0);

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
              Build a steady practice habit from your approved question bank.
            </h2>
            <p className="mt-4 text-base text-emerald-50/90">
              Review your progress, focus on the questions that need attention,
              and start your next practice session from one place.
            </p>
          </div>
          <div className="rounded-3xl border border-white/10 bg-white/10 p-5 backdrop-blur">
            <div className="flex items-center gap-3 text-emerald-100">
              <Target size={18} />
              <span className="text-sm">Current accuracy</span>
            </div>
            <p className="mt-4 text-3xl font-semibold">{stats ? String(Math.round(stats.accuracy_percent)) + "%" : "—"}</p>
            <p className="mt-2 text-sm text-emerald-100/80">
              Across submitted answers
            </p>
          </div>
        </div>
      </motion.section>

      <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {statsLoading ? <div className="md:col-span-2 xl:col-span-4"><LoadingState message="Loading your progress…" /></div> : null}
        {!statsLoading && statsError ? <div className="md:col-span-2 xl:col-span-4"><ErrorState message={statsError} onRetry={() => void loadDashboard()} /></div> : null}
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
                  void loadDashboard()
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
            {studyRhythm.map((day) => (
              <div key={day.key} className="flex items-center gap-3">
                <span className="w-12 text-sm text-slate-400">{day.label}</span>
                <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-800">
                  <div
                    className="h-full rounded-full bg-emerald-500"
                    style={{ width: String((day.attempts / maxDailyAttempts) * 100) + "%" }}
                  />
                </div>
                <span className="w-6 text-right text-xs text-slate-400" title={String(day.questions) + " questions"}>
                  {day.attempts}
                </span>
              </div>
            ))}
            <p className="text-xs text-slate-500">
              {activityError
                ? activityError
                : totalRecentAttempts
                  ? String(totalRecentAttempts) + " quiz" + (totalRecentAttempts === 1 ? "" : "zes") + " in the last 7 days"
                  : "No quiz attempts in the last 7 days"}
            </p>
          </div>
          <Button onClick={() => nav("/statistics")} className="mt-6 w-full border-white/10 bg-emerald-500/15 text-emerald-300">
            View detailed analytics <ArrowRight size={14} className="ml-2" />
          </Button>
        </Card>
      </section>
    </div>
  );
}
