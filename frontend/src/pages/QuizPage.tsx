import { motion } from "framer-motion";
import {
  ChevronLeft,
  ChevronRight,
  Clock3,
  Flag,
  Pause,
  Play,
  Sparkles,
  X,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { Button, Card } from "../components/ui";
import { questions as mockQuestions } from "../data/mockData";
import {
  fetchRandomQuiz,
  fetchTopicQuiz,
  submitQuiz,
  type QuizCategory,
  type QuizQuestionPayload,
} from "../utils/api";
import { notify } from "../utils/toast";
import {
  clearQuizSession,
  loadQuizSession,
  saveQuizSession,
  type QuizQuestion,
  type QuizSession,
} from "../utils/quizSession";

type QuizRouteState = {
  quizTitle?: string;
  topicNames?: string[];
  topicCode?: string;
  backendFetch?: string;
  count?: number;
  durationMinutes?: number;
  category?: QuizCategory;
  resumeSession?: boolean;
  quizPayload?: QuizQuestionPayload[];
};

function cleanQuizOptionText(text: string, explanation = "") {
  let cleaned = text || "";

  try {
    const escapeRegExp = (value: string) =>
      value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const trimmedExplanation = explanation.trim();

    if (trimmedExplanation) {
      const explanationPrefix = trimmedExplanation
        .slice(0, Math.min(40, trimmedExplanation.length))
        .toLowerCase();
      const prefixIndex = cleaned.toLowerCase().indexOf(explanationPrefix);
      if (prefixIndex > 0) cleaned = cleaned.slice(0, prefixIndex).trim();
      cleaned = cleaned
        .replace(new RegExp(escapeRegExp(trimmedExplanation), "i"), "")
        .trim();
    }

    cleaned = cleaned
      .replace(
        /\bChoice\s*["']?[A-Z]["']?\s*(is|was)?\s*(correct|incorrect)[\s\S]*/i,
        "",
      )
      .split(/\b(Explanation|Answer|Correct|Reason)[\s:\-]?/i)[0]
      .trim();
  } catch {
    // Keep the original option if a malformed imported explanation cannot be cleaned.
  }

  return cleaned || text;
}

function sanitizeQuizQuestions(questions: QuizQuestion[]) {
  return questions.map((question) => ({
    ...question,
    options: question.options.map((option) =>
      cleanQuizOptionText(option, question.explanation),
    ),
  }));
}

function normalizeSavedAnswers(
  session: QuizSession,
  sanitizedQuestions: QuizQuestion[],
) {
  return Object.entries(session.answers).reduce<Record<number, string>>(
    (normalized, [questionId, answer]) => {
      const id = Number(questionId);
      const originalQuestion = session.quizQuestions.find((question) => question.id === id);
      const sanitizedQuestion = sanitizedQuestions.find((question) => question.id === id);
      const selectedIndex = originalQuestion?.options.indexOf(answer) ?? -1;
      normalized[id] = sanitizedQuestion?.options[selectedIndex] ?? answer;
      return normalized;
    },
    {},
  );
}

const categoryLabels: Record<QuizCategory, string> = {
  all: "All questions",
  attempted: "Attempted",
  unattempted: "Unattempted",
  incorrect: "Incorrect",
  unattempted_or_incorrect: "Unattempted or incorrect",
};

function mapPayloadQuestions(payload?: QuizQuestionPayload[]): QuizQuestion[] {
  return (
    payload?.map((item) => {
      const explanation = item.explanation ?? "";
      const rawOptions = item.options.map((option) =>
        typeof option === "string"
          ? option
          : option.text ?? option.option_text ?? "",
      );

      return {
        id: item.id,
        stem: item.stem ?? item.question_text ?? "Untitled question",
        options: rawOptions.map((option) => cleanQuizOptionText(option, explanation)),
        optionLabels: item.options.map((option, index) =>
          typeof option === "string"
            ? String.fromCharCode(65 + index)
            : option.label ?? option.option_label ?? String.fromCharCode(65 + index),
        ),
        answer: item.answer ?? item.correct_option,
        correct_option: item.correct_option ?? item.answer,
        explanation,
        concept: item.concept,
      };
    }) ?? []
  );
}

function formatTime(seconds: number) {
  const minutes = Math.floor(seconds / 60);
  const remaining = seconds % 60;
  return `${String(minutes).padStart(2, "0")}:${String(remaining).padStart(2, "0")}`;
}

export default function QuizPage() {
  const location = useLocation();
  const navigate = useNavigate();
  const state = (location.state as QuizRouteState) || {};
  const restoredSession = useState(() =>
    state.resumeSession ? loadQuizSession() : null,
  )[0];
  const restoredQuizQuestions = restoredSession
    ? sanitizeQuizQuestions(restoredSession.quizQuestions)
    : null;
  const restoredAnswers = restoredSession
    ? normalizeSavedAnswers(restoredSession, restoredQuizQuestions ?? [])
    : {};
  const initialDuration =
    restoredSession?.durationSeconds ?? (state.durationMinutes ?? 0) * 60;
  const initialQuestions =
    restoredQuizQuestions ??
    (state.quizPayload?.length
      ? mapPayloadQuestions(state.quizPayload)
      : state.topicNames?.length
        ? mapPayloadQuestions(
            mockQuestions
              .filter((question) => state.topicNames?.includes(question.topic))
              .map((question) => ({
                id: question.id,
                question_text: question.stem,
                options: question.options,
                answer: question.answer,
                explanation: question.explanation,
                concept: question.concept,
              })),
          )
        : mapPayloadQuestions(
            mockQuestions.map((question) => ({
              id: question.id,
              question_text: question.stem,
              options: question.options,
              answer: question.answer,
              explanation: question.explanation,
              concept: question.concept,
            })),
          ));
  const shouldFetchQuiz =
    !restoredSession &&
    !state.quizPayload?.length &&
    (!location.state || ["random", "topic"].includes(state.backendFetch ?? ""));

  const [quizQuestions, setQuizQuestions] = useState<QuizQuestion[]>(initialQuestions);
  const [topicNames, setTopicNames] = useState<string[] | undefined>(
    restoredSession?.topicNames ?? state.topicNames,
  );
  const [isLoading, setIsLoading] = useState(shouldFetchQuiz);
  const [error, setError] = useState<string | null>(null);
  const [cycleRestarted, setCycleRestarted] = useState(false);
  const [current, setCurrent] = useState(restoredSession?.current ?? 0);
  const [answers, setAnswers] = useState<Record<number, string>>(
    restoredAnswers,
  );
  const [review, setReview] = useState<number[]>(restoredSession?.review ?? []);
  const [durationSeconds] = useState(initialDuration);
  const [remainingSeconds, setRemainingSeconds] = useState(
    restoredSession?.remainingSeconds ?? initialDuration,
  );
  const [isPaused, setIsPaused] = useState(restoredSession?.paused ?? false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const startedAt = useRef(Date.now());
  const submissionId = useRef(
    typeof crypto !== "undefined" && crypto.randomUUID
      ? crypto.randomUUID()
      : `${Date.now()}-${Math.random().toString(36).slice(2)}`,
  );
  const submitRef = useRef<() => Promise<void>>(async () => undefined);

  const loadQuiz = async () => {
    if (!shouldFetchQuiz) return;
    setIsLoading(true);
    setError(null);
    try {
      const response =
        state.backendFetch === "topic" && state.topicCode
          ? await fetchTopicQuiz(state.topicCode, state.count ?? 10, state.category ?? "all")
          : await fetchRandomQuiz(state.count ?? 10, state.category ?? "all");
      const mapped = mapPayloadQuestions(response.questions);
      if (!mapped.length) {
        setError(
          state.category && state.category !== "all"
            ? `There are no ${categoryLabels[state.category].toLowerCase()} questions available yet.`
            : "There are no approved questions available yet. Import a PDF first.",
        );
        return;
      }
      setQuizQuestions(mapped);
      setCycleRestarted(response.exhausted);
      setTopicNames(
        [...new Set(
          response.questions
            .map((question) => question.topic_name || question.topic)
            .filter(Boolean) as string[],
        )],
      );
      setCurrent(0);
      setAnswers({});
      setReview([]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load the quiz.");
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    void loadQuiz();
    // The route state identifies a new quiz; the submit/session state is intentionally local.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [state.backendFetch, state.topicCode, state.count, state.category, state.quizPayload, state.resumeSession]);

  useEffect(() => {
    if (isPaused || isSubmitting || durationSeconds <= 0 || remainingSeconds <= 0) {
      return;
    }
    const interval = window.setInterval(() => {
      setRemainingSeconds((value) => {
        if (value <= 1) {
          window.setTimeout(() => void submitRef.current(), 0);
          return 0;
        }
        return value - 1;
      });
    }, 1000);
    return () => window.clearInterval(interval);
  }, [durationSeconds, isPaused, isSubmitting]);

  useEffect(() => {
    if (isLoading || !quizQuestions.length) return;
    saveQuizSession({
      quizQuestions,
      answers,
      review,
      current,
      remainingSeconds,
      durationSeconds,
      quizTitle: state.quizTitle,
      topicNames,
      topicCode: state.topicCode,
      category: state.category,
      paused: isPaused,
      savedAt: Date.now(),
    });
  }, [
    answers,
    current,
    durationSeconds,
    isLoading,
    isPaused,
    quizQuestions,
    remainingSeconds,
    review,
    state.quizTitle,
    state.topicCode,
    topicNames,
    state.category,
  ]);

  useEffect(() => {
    const onVisibilityChange = () => {
      if (document.hidden && !isPaused && !isSubmitting) {
        setIsPaused(true);
        notify("Quiz paused while the tab is hidden.", "info");
      }
    };
    document.addEventListener("visibilitychange", onVisibilityChange);
    return () => document.removeEventListener("visibilitychange", onVisibilityChange);
  }, [isPaused, isSubmitting]);

  const handleSubmit = async () => {
    if (isSubmitting || !quizQuestions.length) return;
    setIsSubmitting(true);
    setSubmitError(null);
    try {
      const result = await submitQuiz({
        submission_id: submissionId.current,
        duration_seconds:
          durationSeconds > 0
            ? Math.max(0, durationSeconds - remainingSeconds)
            : Math.max(0, Math.round((Date.now() - startedAt.current) / 1000)),
        answers: quizQuestions.map((question) => {
          const selected = answers[question.id] ?? "";
          const selectedIndex = question.options.indexOf(selected);
          return {
            question_id: question.id,
            selected_option: question.optionLabels?.[selectedIndex] ?? selected,
          };
        }),
        questions: quizQuestions,
      });
      clearQuizSession();
      notify("Quiz submitted", "success");
      navigate(`/review/${result.attempt_id}`);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Quiz submission failed.";
      setSubmitError(message);
      notify(message, "error");
    } finally {
      setIsSubmitting(false);
    }
  };
  submitRef.current = handleSubmit;

  const question = quizQuestions[current];
  const progress = useMemo(
    () => (quizQuestions.length ? Math.round(((current + 1) / quizQuestions.length) * 100) : 0),
    [current, quizQuestions.length],
  );

  if (isLoading) {
    return (
      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <p className="text-sm text-emerald-300">Preparing your quiz</p>
        <h2 className="mt-2 text-2xl font-semibold">Loading questions…</h2>
        <div className="mt-5 space-y-3"><div className="h-4 rounded-full bg-slate-800" /><div className="h-4 w-5/6 rounded-full bg-slate-800" /><div className="h-4 w-3/4 rounded-full bg-slate-800" /></div>
      </Card>
    );
  }

  if (error || !question) {
    return (
      <Card className="border-rose-500/20 bg-slate-900/70 text-slate-100">
        <p className="text-sm text-rose-300">Quiz unavailable</p>
        <h2 className="mt-2 text-2xl font-semibold">Unable to start your quiz</h2>
        <p className="mt-3 text-sm text-slate-400">{error || "No questions are available."}</p>
        <div className="mt-5 flex gap-3"><Button onClick={() => void loadQuiz()} className="border-emerald-500/30 bg-emerald-500/15 text-emerald-200">Try again</Button><Button onClick={() => navigate("/quiz/setup")} className="border-white/10 bg-white/5 text-slate-300">Back to setup</Button></div>
      </Card>
    );
  }

  const selectOption = (option: string) => {
    if (isPaused) return;
    setAnswers((previous) => ({ ...previous, [question.id]: option }));
  };

  const toggleReview = () => {
    if (isPaused) return;
    setReview((previous) => previous.includes(question.id) ? previous.filter((id) => id !== question.id) : [...previous, question.id]);
  };

  return (
    <div className="space-y-6">
      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <p className="text-sm text-emerald-300">Adaptive assessment</p>
            <h2 className="mt-1 text-2xl font-semibold">{state.quizTitle || restoredSession?.quizTitle || "Practice quiz"}</h2>
            <p className="mt-2 text-sm text-slate-400">{state.category && state.category !== "all" ? categoryLabels[state.category] : "Questions are selected from your practice bank."}</p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <div className="rounded-full border border-white/10 bg-white/5 px-3 py-2 text-sm text-slate-200">Q {current + 1} / {quizQuestions.length}</div>
            <div className="rounded-full border border-white/10 bg-white/5 px-3 py-2 text-sm text-slate-200">{progress}% complete</div>
            <div className={`rounded-full border px-3 py-2 text-sm ${isPaused ? "border-amber-400/30 bg-amber-400/10 text-amber-200" : "border-emerald-400/20 bg-emerald-500/10 text-emerald-300"}`}>
              <Clock3 size={14} className="mr-2 inline" /> {durationSeconds > 0 ? formatTime(remainingSeconds) : "No limit"}
            </div>
            <Button onClick={() => setIsPaused((value) => !value)} className="border-white/10 bg-white/5 text-slate-200">
              {isPaused ? <Play size={14} className="mr-2" /> : <Pause size={14} className="mr-2" />}{isPaused ? "Resume" : "Pause"}
            </Button>
          </div>
        </div>
        {cycleRestarted ? <p className="mt-4 rounded-xl border border-amber-400/20 bg-amber-400/10 px-3 py-2 text-sm text-amber-200">All questions have been attempted. This quiz is recycling the least-attempted questions first.</p> : null}
        {state.count && quizQuestions.length < state.count ? <p className="mt-3 text-sm text-slate-400">Only {quizQuestions.length} approved questions are currently available.</p> : null}
      </Card>

      <div className="grid gap-6 xl:grid-cols-[1.2fr_0.35fr]">
        <div className="space-y-6">
          <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="rounded-[32px] border border-white/10 bg-slate-900/70 p-6 shadow-2xl shadow-black/20">
            <div className="flex items-center justify-between"><div className="flex items-center gap-2 text-emerald-300"><Sparkles size={16} /><span className="text-sm font-medium">Question {current + 1}</span></div><span className="text-xs text-slate-500">{question.correct_option ? "Answer key available" : "Answer key pending"}</span></div>
            <h3 className="mt-5 text-2xl font-semibold leading-relaxed text-white">{question.stem}</h3>
            <div className="mt-6 grid gap-3">
              {question.options.map((option, index) => {
                const selected = answers[question.id] === option;
                return <motion.button key={`${question.id}-${index}`} whileTap={{ scale: 0.98 }} onClick={() => selectOption(option)} disabled={isPaused} className={`rounded-2xl border p-4 text-left text-base transition ${selected ? "border-emerald-400 bg-emerald-500/15 text-emerald-200" : "border-white/10 bg-slate-800/70 text-slate-200 hover:border-emerald-500/40 hover:bg-slate-800"}`}><div className="flex items-center gap-3"><span className={`flex h-8 w-8 items-center justify-center rounded-full text-sm font-semibold ${selected ? "bg-emerald-500 text-white" : "bg-slate-700 text-slate-300"}`}>{question.optionLabels?.[index] ?? String.fromCharCode(65 + index)}</span><span>{option}</span></div></motion.button>;
              })}
            </div>
          </motion.div>

          <div className="sticky bottom-4 z-20 rounded-2xl border border-white/10 bg-slate-900/90 p-4 backdrop-blur">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <Button disabled={isPaused} onClick={() => setCurrent((value) => Math.max(0, value - 1))} className="border-white/10 bg-white/5 text-slate-200"><ChevronLeft size={14} className="mr-2" /> Previous</Button>
              <Button disabled={isPaused} onClick={toggleReview} className="border-white/10 bg-white/5 text-slate-200"><Flag size={14} className="mr-2" /> Mark review</Button>
              <Button disabled={isPaused} onClick={() => setCurrent((value) => Math.min(quizQuestions.length - 1, value + 1))} className="border-emerald-500/30 bg-emerald-500/15 text-emerald-200">Next <ChevronRight size={14} className="ml-2" /></Button>
              <Button onClick={() => void handleSubmit()} disabled={isSubmitting} className="border-emerald-500/30 bg-emerald-500 text-white">{isSubmitting ? "Submitting…" : "Submit"}</Button>
            </div>
            {submitError ? <p className="mt-3 text-sm text-rose-300">{submitError}</p> : null}
          </div>
        </div>

        <aside className="rounded-[32px] border border-white/10 bg-slate-900/70 p-5 text-slate-100 shadow-2xl shadow-black/20"><div className="flex items-center justify-between"><h3 className="text-lg font-semibold">Navigator</h3><button className="rounded-full border border-white/10 p-2 text-slate-300" onClick={() => navigate("/quiz/setup")}><X size={14} /></button></div><div className="mt-6 grid grid-cols-3 gap-2">{quizQuestions.map((item, index) => { const answerState = answers[item.id] ? "answered" : review.includes(item.id) ? "review" : "unanswered"; const color = answerState === "answered" ? "bg-emerald-500" : answerState === "review" ? "bg-amber-400" : "bg-slate-700"; return <button key={item.id} onClick={() => !isPaused && setCurrent(index)} className={`flex h-11 items-center justify-center rounded-xl text-sm font-semibold text-white ${color} ${index === current ? "ring-2 ring-white" : ""}`}>{index + 1}</button>; })}</div><div className="mt-6 space-y-3 text-sm text-slate-400"><div><span className="mr-2 inline-block h-3 w-3 rounded-full bg-emerald-500" />Answered</div><div><span className="mr-2 inline-block h-3 w-3 rounded-full bg-amber-400" />Review</div><div><span className="mr-2 inline-block h-3 w-3 rounded-full bg-slate-700" />Unanswered</div></div></aside>
      </div>

      {isPaused ? <div className="fixed inset-0 z-40 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm"><Card className="w-full max-w-md border-amber-400/20 bg-slate-900 text-slate-100"><p className="text-sm text-amber-300">Quiz paused</p><h2 className="mt-2 text-2xl font-semibold">Your progress is saved</h2><p className="mt-3 text-sm text-slate-400">The timer is paused. You can resume now or leave and continue this session later from Quiz setup.</p><div className="mt-6 flex flex-wrap gap-3"><Button onClick={() => setIsPaused(false)} className="border-emerald-500/30 bg-emerald-500 text-white"><Play size={14} className="mr-2" /> Continue quiz</Button><Button onClick={() => navigate("/quiz/setup")} className="border-white/10 bg-white/5 text-slate-300">Save and exit</Button></div></Card></div> : null}
    </div>
  );
}
