import { ListChecks, Play, Search, Trash2, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState } from "../components/AsyncState";
import { Button, Card } from "../components/ui";
import {
  fetchQuestions,
  fetchQuestion,
  deleteQuestion,
  type QuestionListItem,
  type QuestionSearchMatch,
  type QuizCategory,
} from "../utils/api";
import { notify } from "../utils/toast";
import { useAuth } from "../auth/AuthContext";

const categoryOptions: Array<{ value: QuizCategory; label: string }> = [
  { value: "all", label: "All" },
  { value: "attempted", label: "Attempted" },
  { value: "unattempted", label: "Unattempted" },
  { value: "incorrect", label: "Incorrect" },
  { value: "unattempted_or_incorrect", label: "Unattempted or incorrect" },
];

const pageSizeOptions = [10, 20, 50, 100];

export default function QuestionsPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const canDelete = user?.role === "admin";
  const [category, setCategory] = useState<QuizCategory>("all");
  const [searchInput, setSearchInput] = useState("");
  const [searchTerm, setSearchTerm] = useState("");
  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(20);
  const [questions, setQuestions] = useState<QuestionListItem[]>([]);
  const [totalQuestions, setTotalQuestions] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [selectedQuestionIds, setSelectedQuestionIds] = useState<Set<number>>(new Set());
  const [matchType, setMatchType] = useState<QuestionSearchMatch>("none");
  const [loading, setLoading] = useState(true);
  const [startingQuiz, setStartingQuiz] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [selectionError, setSelectionError] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadQuestions = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchQuestions(category, searchTerm, page, perPage);
      setQuestions(result.items);
      setMatchType(result.match_type ?? "none");
      setTotalQuestions(result.total);
      setTotalPages(result.total_pages);
      if (result.page !== page) setPage(result.page);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Questions could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, [category, page, perPage, searchTerm]);

  useEffect(() => {
    void loadQuestions();
  }, [loadQuestions]);

  const submitSearch = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setPage(1);
    setSearchTerm(searchInput.trim());
  };

  const clearSearch = () => {
    setSearchInput("");
    setPage(1);
    setSearchTerm("");
  };

  const changeCategory = (nextCategory: QuizCategory) => {
    setPage(1);
    setCategory(nextCategory);
  };

  const changePageSize = (nextPerPage: number) => {
    setPage(1);
    setPerPage(nextPerPage);
  };

  const pageWindowStart = Math.max(
    1,
    Math.min(page - 4, totalPages - 4),
  );
  const pageWindowEnd = Math.min(totalPages, pageWindowStart + 4);
  const pageNumbers = Array.from(
    { length: Math.max(0, pageWindowEnd - pageWindowStart + 1) },
    (_, index) => pageWindowStart + index,
  );

  const toggleQuestion = (questionId: number) => {
    setSelectionError(null);
    setSelectedQuestionIds((previous) => {
      const next = new Set(previous);
      if (next.has(questionId)) next.delete(questionId);
      else next.add(questionId);
      return next;
    });
  };

  const allVisibleSelected =
    questions.length > 0 && questions.every((question) => selectedQuestionIds.has(question.id));

  const toggleVisibleQuestions = () => {
    setSelectionError(null);
    setSelectedQuestionIds((previous) => {
      const next = new Set(previous);
      if (allVisibleSelected) {
        questions.forEach((question) => next.delete(question.id));
      } else {
        questions.forEach((question) => next.add(question.id));
      }
      return next;
    });
  };

  const attemptSelected = async () => {
    const selectedIds = Array.from(selectedQuestionIds);
    if (!selectedIds.length) return;

    setStartingQuiz(true);
    setSelectionError(null);
    try {
      const quizPayload = await Promise.all(selectedIds.map((questionId) => fetchQuestion(questionId)));
      navigate("/quiz", {
        state: {
          quizTitle: `${selectedIds.length} selected question${selectedIds.length === 1 ? "" : "s"}`,
          quizPayload,
          category,
        },
      });
    } catch (err) {
      setSelectionError(err instanceof Error ? err.message : "The selected questions could not be opened.");
    } finally {
      setStartingQuiz(false);
    }
  };

  const deleteSelected = async () => {
    const selectedIds = Array.from(selectedQuestionIds);
    if (!selectedIds.length || deleting) return;

    const questionLabel = `${selectedIds.length} question${selectedIds.length === 1 ? "" : "s"}`;
    if (!window.confirm(`Delete ${questionLabel}? This cannot be undone.`)) return;

    setDeleting(true);
    setSelectionError(null);
    const results = await Promise.allSettled(selectedIds.map((questionId) => deleteQuestion(questionId)));
    const deletedIds = selectedIds.filter((_, index) => results[index].status === "fulfilled");
    const failedCount = results.length - deletedIds.length;

    setSelectedQuestionIds((previous) => {
      const next = new Set(previous);
      deletedIds.forEach((questionId) => next.delete(questionId));
      return next;
    });

    if (failedCount) {
      setSelectionError(
        `${deletedIds.length} question${deletedIds.length === 1 ? "" : "s"} deleted, but ${failedCount} could not be deleted.`,
      );
    } else {
      notify(`${questionLabel} deleted`, "success");
    }

    try {
      await loadQuestions();
    } finally {
      setDeleting(false);
    }
  };

  if (loading) return <LoadingState message="Loading your questions…" />;
  if (error) return <ErrorState message={error} onRetry={() => void loadQuestions()} />;

  return (
    <div className="space-y-6">
      <Card className="border-white/10 bg-slate-900/70 text-slate-100">
        <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
          <div>
            <p className="text-sm text-emerald-300">Question library</p>
            <h2 className="mt-2 text-2xl font-semibold">Browse your questions</h2>
            <p className="mt-2 text-sm text-slate-400">Filter your approved questions by practice status.</p>
          </div>
          <div className="min-w-56">
            <label className="block text-sm text-slate-400" htmlFor="question-category">Category</label>
            <select
              id="question-category"
              value={category}
              onChange={(event) => changeCategory(event.target.value as QuizCategory)}
              className="mt-2 w-full rounded-xl border border-white/10 bg-slate-800 px-3 py-2 text-sm text-white outline-none focus:border-emerald-400"
            >
              {categoryOptions.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}
            </select>
          </div>
        </div>
        <form className="mt-6 flex flex-col gap-3 sm:flex-row" onSubmit={submitSearch}>
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" size={17} />
            <input
              value={searchInput}
              onChange={(event) => setSearchInput(event.target.value)}
              aria-label="Search questions"
              placeholder="Search questions by word or phrase"
              className="w-full rounded-xl border border-white/10 bg-slate-800 py-2.5 pl-10 pr-10 text-sm text-white outline-none placeholder:text-slate-500 focus:border-emerald-400"
            />
            {searchInput ? (
              <button
                type="button"
                onClick={clearSearch}
                aria-label="Clear question search"
                className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 transition hover:text-white"
              >
                <X size={16} />
              </button>
            ) : null}
          </div>
          <Button type="submit" className="border-emerald-500/30 bg-emerald-500/15 text-emerald-200">
            <Search size={15} className="mr-2" /> Search
          </Button>
        </form>
        {searchTerm && matchType === "similarity" ? (
          <p className="mt-3 rounded-xl border border-amber-400/20 bg-amber-400/10 px-3 py-2 text-sm text-amber-200">
            No exact word matches found. Showing the closest questions instead.
          </p>
        ) : null}
        {selectionError ? (
          <p className="mt-3 rounded-xl border border-rose-400/20 bg-rose-500/10 px-3 py-2 text-sm text-rose-200">
            {selectionError}
          </p>
        ) : null}
      </Card>

      {!questions.length ? (
        <EmptyState
          title="No questions found"
          message={searchTerm ? `No exact or similar questions matched “${searchTerm}”. Try another word or phrase.` : "Try another category or import more questions."}
        />
      ) : (
        <Card className="border-white/10 bg-slate-900/70 text-slate-100">
          <div className="mb-4 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <div>
              <h3 className="text-lg font-semibold">
                {totalQuestions} {matchType === "similarity" ? "closest matches" : "questions"}
              </h3>
              {selectedQuestionIds.size ? (
                <p className="mt-1 text-sm text-emerald-300">{selectedQuestionIds.size} selected</p>
              ) : null}
            </div>
            <div className="flex flex-wrap gap-2">
              <Button
                onClick={toggleVisibleQuestions}
                className="border-white/10 bg-white/5 text-slate-200"
              >
                <ListChecks size={15} className="mr-2" />
                {allVisibleSelected ? "Clear visible" : "Select visible"}
              </Button>
              <Button
                onClick={() => void attemptSelected()}
                disabled={!selectedQuestionIds.size || startingQuiz || deleting}
                className="border-emerald-500/30 bg-emerald-500 text-white disabled:cursor-not-allowed disabled:opacity-50"
              >
                <Play size={15} className="mr-2" />
                {startingQuiz ? "Opening quiz…" : `Attempt selected${selectedQuestionIds.size ? ` (${selectedQuestionIds.size})` : ""}`}
              </Button>
              {canDelete ? (
                <Button
                  onClick={() => void deleteSelected()}
                  disabled={!selectedQuestionIds.size || deleting || startingQuiz}
                  className="border-rose-500/30 bg-rose-500/15 text-rose-200 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  <Trash2 size={15} className="mr-2" />
                  {deleting ? "Deleting..." : `Delete selected${selectedQuestionIds.size ? ` (${selectedQuestionIds.size})` : ""}`}
                </Button>
              ) : null}
              <Button
                onClick={() => navigate("/quiz/setup", { state: { quizTitle: `${categoryOptions.find((option) => option.value === category)?.label} questions`, category } })}
                className="border-emerald-500/30 bg-emerald-500/15 text-emerald-200"
              >
                Practice this list
              </Button>
            </div>
          </div>
          <div className="space-y-3">
            {questions.map((question) => (
              <article
                key={question.id}
                className={`rounded-2xl border bg-slate-800/70 p-4 transition ${selectedQuestionIds.has(question.id) ? "border-emerald-400/60 ring-1 ring-emerald-400/20" : "border-white/10"}`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <label className="flex cursor-pointer items-center gap-3">
                    <input
                      type="checkbox"
                      checked={selectedQuestionIds.has(question.id)}
                      onChange={() => toggleQuestion(question.id)}
                      className="h-4 w-4 rounded border-slate-500 accent-emerald-500"
                      aria-label={`Select question ${question.id}`}
                    />
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Question {question.id}</span>
                  </label>
                  <div className="flex items-center gap-2">
                    <span className={`rounded-full px-3 py-1 text-xs ${question.status === "Incorrect" ? "bg-rose-500/15 text-rose-300" : question.status === "Attempted" ? "bg-emerald-500/15 text-emerald-300" : "bg-slate-700 text-slate-300"}`}>
                      {question.status}
                    </span>
                  </div>
                </div>
                <p className="mt-3 leading-relaxed text-slate-100">{question.question_text}</p>
                <p className="mt-3 text-xs text-slate-500">{question.attempts} attempts · {question.incorrect_attempts} incorrect</p>
              </article>
            ))}
          </div>
          <div className="mt-6 flex flex-col gap-4 border-t border-white/10 pt-5 lg:flex-row lg:items-center lg:justify-between">
            <label className="flex items-center gap-2 text-sm text-slate-400">
              Questions per page
              <select
                value={perPage}
                onChange={(event) => changePageSize(Number(event.target.value))}
                className="rounded-lg border border-white/10 bg-slate-800 px-2.5 py-2 text-sm text-white outline-none focus:border-emerald-400"
                aria-label="Questions per page"
              >
                {pageSizeOptions.map((size) => <option key={size} value={size}>{size}</option>)}
              </select>
            </label>
            <div className="flex flex-wrap items-center gap-2" aria-label="Question list pagination">
              <button
                type="button"
                onClick={() => setPage((currentPage) => Math.max(1, currentPage - 1))}
                disabled={page === 1}
                className="rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-sm text-slate-200 transition hover:border-emerald-400/50 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Previous
              </button>
              <button
                type="button"
                onClick={() => setPage(1)}
                disabled={page === 1}
                className="rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-sm text-slate-200 transition hover:border-emerald-400/50 disabled:cursor-not-allowed disabled:opacity-40"
              >
                First
              </button>
              {pageNumbers.map((pageNumber) => (
                <button
                  type="button"
                  key={pageNumber}
                  onClick={() => setPage(pageNumber)}
                  aria-current={pageNumber === page ? "page" : undefined}
                  className={`h-9 min-w-9 rounded-lg border px-2.5 text-sm transition ${pageNumber === page ? "border-emerald-400 bg-emerald-500/15 text-emerald-200" : "border-white/10 bg-white/5 text-slate-200 hover:border-emerald-400/50"}`}
                >
                  {pageNumber}
                </button>
              ))}
              <button
                type="button"
                onClick={() => setPage(totalPages)}
                disabled={page === totalPages}
                className="rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-sm text-slate-200 transition hover:border-emerald-400/50 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Last
              </button>
              <button
                type="button"
                onClick={() => setPage((currentPage) => Math.min(totalPages, currentPage + 1))}
                disabled={page === totalPages}
                className="rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-sm text-slate-200 transition hover:border-emerald-400/50 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </div>
        </Card>
      )}

      <Button onClick={() => navigate("/import")} className="border-white/10 bg-white/5 text-slate-300">
        Import more questions
      </Button>
    </div>
  );
}
