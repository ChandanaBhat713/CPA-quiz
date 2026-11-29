import type { QuizCategory } from "./api";

export const QUIZ_SESSION_KEY = "apex-learn.quiz-session.v1";

export type QuizQuestion = {
  id: number;
  stem: string;
  options: string[];
  optionLabels?: string[];
  answer?: string;
  correct_option?: string;
  explanation?: string;
  concept?: string;
};

export type QuizSession = {
  quizQuestions: QuizQuestion[];
  answers: Record<number, string>;
  review: number[];
  current: number;
  remainingSeconds: number;
  durationSeconds: number;
  quizTitle?: string;
  topicNames?: string[];
  topicCode?: string;
  category?: QuizCategory;
  paused: boolean;
  savedAt: number;
};

export function loadQuizSession(): QuizSession | null {
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(QUIZ_SESSION_KEY);
    return raw ? (JSON.parse(raw) as QuizSession) : null;
  } catch {
    return null;
  }
}

export function saveQuizSession(session: QuizSession) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(QUIZ_SESSION_KEY, JSON.stringify(session));
  } catch {
    // Local persistence is helpful but must not interrupt a quiz.
  }
}

export function clearQuizSession() {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(QUIZ_SESSION_KEY);
}
