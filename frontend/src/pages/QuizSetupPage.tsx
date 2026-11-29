import { Clock3, Play, RotateCcw } from "lucide-react";
import { useMemo, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { Button, Card } from "../components/ui";
import type { QuizCategory } from "../utils/api";
import { clearQuizSession, loadQuizSession } from "../utils/quizSession";

type SetupRouteState = {
  topicCode?: string;
  topicNames?: string[];
  quizTitle?: string;
  category?: QuizCategory;
};

const countOptions = [5, 10, 15, 20, 30, 50];
const timerOptions = [0, 5, 10, 15, 20, 30, 45, 60];
const categoryOptions: Array<{ value: QuizCategory; label: string; description: string }> = [
  { value: "all", label: "All questions", description: "Use the full approved question bank" },
  { value: "attempted", label: "Attempted", description: "Questions seen at least once" },
  { value: "unattempted", label: "Unattempted", description: "Questions not seen yet" },
  { value: "incorrect", label: "Incorrect", description: "Questions answered incorrectly" },
  { value: "unattempted_or_incorrect", label: "Unattempted or incorrect", description: "Questions needing another look" },
];

export default function QuizSetupPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const routeState = (location.state as SetupRouteState) || {};
  const savedSession = useMemo(() => loadQuizSession(), []);
  const [questionCount, setQuestionCount] = useState(10);
  const [timerMinutes, setTimerMinutes] = useState(20);
  const [category, setCategory] = useState<QuizCategory>(routeState.category ?? "all");

  const startQuiz = () => {
    clearQuizSession();
    navigate("/quiz", {
      state: {
        quizTitle: routeState.quizTitle || "Random practice quiz",
        topicNames: routeState.topicNames,
        topicCode: routeState.topicCode,
        backendFetch: routeState.topicCode ? "topic" : "random",
        count: questionCount,
        durationMinutes: timerMinutes,
        category,
      },
    });
  };

  const resumeQuiz = () => {
    navigate("/quiz", { state: { resumeSession: true } });
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <p className="text-sm text-emerald-300">Quiz setup</p>
        <h2 className="mt-2 text-3xl font-semibold">Build your practice session</h2>
        <p className="mt-3 text-sm text-slate-400">
          Questions with fewer previous attempts are selected first. Once every question has been attempted, the cycle starts again.
        </p>
      </Card>

      {savedSession ? (
        <Card className="border-amber-400/20 bg-amber-500/10 text-slate-100">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <p className="text-sm text-amber-300">Unfinished session available</p>
              <h3 className="mt-1 text-lg font-semibold">Continue where you left off</h3>
              <p className="mt-1 text-sm text-slate-300">
                {savedSession.quizQuestions.length} questions · {savedSession.remainingSeconds > 0 ? `${Math.ceil(savedSession.remainingSeconds / 60)} minutes remaining` : "time expired"}
              </p>
            </div>
            <Button onClick={resumeQuiz} className="border-amber-400/30 bg-amber-400/15 text-amber-100">
              <RotateCcw size={14} className="mr-2" /> Resume session
            </Button>
          </div>
        </Card>
      ) : null}

      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div className="grid gap-6 md:grid-cols-3">
          <div>
            <label className="text-sm text-slate-400" htmlFor="question-count">Number of questions</label>
            <input
              id="question-count"
              type="number"
              min={1}
              max={100}
              value={questionCount}
              onChange={(event) => setQuestionCount(Math.max(1, Math.min(100, Number(event.target.value) || 1)))}
              className="mt-2 w-full rounded-xl border border-white/10 bg-slate-800 px-3 py-3 text-white outline-none focus:border-emerald-400"
            />
            <div className="mt-3 flex flex-wrap gap-2">
              {countOptions.map((count) => (
                <button key={count} onClick={() => setQuestionCount(count)} className={`rounded-full border px-3 py-1 text-xs ${questionCount === count ? "border-emerald-400 bg-emerald-500/15 text-emerald-200" : "border-white/10 bg-white/5 text-slate-400"}`}>
                  {count}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="text-sm text-slate-400" htmlFor="category">Question category</label>
            <select id="category" value={category} onChange={(event) => setCategory(event.target.value as QuizCategory)} className="mt-2 w-full rounded-xl border border-white/10 bg-slate-800 px-3 py-3 text-white outline-none focus:border-emerald-400">
              {categoryOptions.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
            </select>
            <p className="mt-3 text-sm text-slate-400">{categoryOptions.find((option) => option.value === category)?.description}</p>
          </div>

          <div>
            <label className="flex items-center gap-2 text-sm text-slate-400" htmlFor="timer"><Clock3 size={14} /> Time limit</label>
            <select id="timer" value={timerMinutes} onChange={(event) => setTimerMinutes(Number(event.target.value))} className="mt-2 w-full rounded-xl border border-white/10 bg-slate-800 px-3 py-3 text-white outline-none focus:border-emerald-400">
              {timerOptions.map((minutes) => <option key={minutes} value={minutes}>{minutes === 0 ? "No time limit" : `${minutes} minutes`}</option>)}
            </select>
            <p className="mt-3 text-sm text-slate-400">The timer pauses when you pause the quiz or leave the tab.</p>
          </div>
        </div>

        <div className="mt-8 flex flex-wrap gap-3">
          <Button onClick={startQuiz} className="border-emerald-500/30 bg-emerald-500 text-white">
            <Play size={14} className="mr-2" /> Start quiz
          </Button>
          {savedSession ? <Button onClick={() => { clearQuizSession(); window.location.reload(); }} className="border-white/10 bg-white/5 text-slate-300">Discard saved session</Button> : null}
        </div>
      </Card>
    </div>
  );
}
