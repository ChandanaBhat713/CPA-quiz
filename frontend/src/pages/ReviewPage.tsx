import { motion } from "framer-motion";
import { ArrowLeft, CheckCircle2, Circle, XCircle } from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { ErrorState, EmptyState, LoadingState } from "../components/AsyncState";
import { Button, Card } from "../components/ui";
import { fetchAttempt, type QuizAttempt } from "../utils/api";

export default function ReviewPage() {
  const { attemptId } = useParams();
  const navigate = useNavigate();
  const [attempt, setAttempt] = useState<QuizAttempt | null>(null);
  const [loading, setLoading] = useState(Boolean(attemptId));
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!attemptId) return;
    setLoading(true);
    setError(null);
    try {
      setAttempt(await fetchAttempt(attemptId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Review could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, [attemptId]);

  useEffect(() => {
    void load();
  }, [load]);

  const answerSummary = useMemo(() => {
    const payload = attempt?.payload;
    if (!payload) return [];
    const answers = new Map(payload.answers.map((answer) => [answer.question_id, answer.selected_option]));
    return payload.questions.map((question) => {
      const selected = answers.get(question.id) ?? "";
      const correctOption = question.correct_option ?? question.answer ?? "";
      const correct = Boolean(correctOption) && selected.toUpperCase() === correctOption.toUpperCase();
      return { question, selected, correct, correctOption };
    });
  }, [attempt]);

  if (!attemptId) {
    return <EmptyState title="No attempt selected" message="Open an attempt from your history to review it." />;
  }
  if (loading) return <LoadingState message="Loading your review…" />;
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;
  if (!attempt) return <EmptyState title="Attempt not found" message="This quiz attempt is no longer available." />;
  if (!attempt.payload || !answerSummary.length) {
    return <EmptyState title="Review data unavailable" message="This attempt was created before review snapshots were enabled." />;
  }

  return (
    <div className="space-y-6">
      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p className="text-sm text-emerald-300">Attempt #{attempt.id}</p>
            <h2 className="mt-2 text-2xl font-semibold">Deep review mode</h2>
            <p className="mt-2 text-sm text-slate-400">{Math.round(attempt.percentage)}% · {attempt.score}/{attempt.total_questions} correct</p>
          </div>
          <Button onClick={() => navigate("/history")} className="border-white/10 bg-white/5 text-slate-200">
            <ArrowLeft size={14} className="mr-2" /> Back to history
          </Button>
        </div>
      </Card>

      <div className="grid gap-6 xl:grid-cols-[1.1fr_0.35fr]">
        <div className="space-y-4">
          {answerSummary.map(({ question, selected, correct, correctOption }, index) => (
            <motion.div key={question.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="rounded-[28px] border border-white/10 bg-slate-900/70 p-6 shadow-xl shadow-black/20">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  {correct ? <CheckCircle2 className="text-emerald-400" /> : <XCircle className="text-rose-400" />}
                  <div>
                    <p className="text-sm text-slate-400">Question {index + 1}</p>
                    <h3 className="text-lg font-semibold text-white">{question.question_text ?? question.stem}</h3>
                  </div>
                </div>
                <span className={`rounded-full px-3 py-1 text-sm ${correct ? "bg-emerald-500/15 text-emerald-300" : "bg-rose-500/15 text-rose-300"}`}>
                  {correct ? "Correct" : "Incorrect"}
                </span>
              </div>
              <div className="mt-6 grid gap-4 md:grid-cols-2">
                <div className="rounded-2xl border border-white/10 bg-slate-800/70 p-4">
                  <p className="text-sm text-slate-400">Your answer</p>
                  <p className="mt-2 font-medium text-white">{selected || "Not answered"}</p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-slate-800/70 p-4">
                  <p className="text-sm text-slate-400">Correct answer</p>
                  <p className="mt-2 font-medium text-white">{correctOption || "Not detected"}</p>
                </div>
              </div>
              <div className="mt-5 rounded-2xl border border-emerald-400/20 bg-emerald-500/10 p-4">
                <p className="text-sm font-semibold text-emerald-300">Explanation</p>
                <p className="mt-2 text-sm text-slate-300">{question.explanation || "No explanation was imported for this question."}</p>
              </div>
            </motion.div>
          ))}
        </div>

        <aside className="rounded-[32px] border border-white/10 bg-slate-900/70 p-5 text-slate-100 shadow-2xl shadow-black/20">
          <h3 className="text-lg font-semibold">Score summary</h3>
          <div className="mt-6 space-y-4">
            <div className="rounded-2xl border border-white/10 bg-slate-800/70 p-4"><p className="text-sm text-slate-400">Accuracy</p><p className="mt-2 text-3xl font-semibold text-white">{Math.round(attempt.percentage)}%</p></div>
            <div className="rounded-2xl border border-white/10 bg-slate-800/70 p-4"><p className="text-sm text-slate-400">Correct</p><p className="mt-2 text-3xl font-semibold text-emerald-300">{attempt.score} / {attempt.total_questions}</p></div>
            <div className="rounded-2xl border border-white/10 bg-slate-800/70 p-4"><p className="flex items-center gap-2 text-sm text-slate-400"><Circle size={12} /> Review the incorrect answers first.</p></div>
          </div>
        </aside>
      </div>
    </div>
  );
}
