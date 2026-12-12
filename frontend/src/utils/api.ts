import { clearAuthToken, getAuthToken, type CurrentUser } from "./auth";

export type QuizOption = {
  id?: number;
  label?: string;
  text?: string;
  option_label?: string;
  option_text?: string;
};

export type QuizQuestionPayload = {
  id: number;
  topic_code?: string;
  topic_name?: string;
  topic?: string;
  stem?: string;
  question_text?: string;
  options: Array<string | QuizOption>;
  answer?: string;
  correct_option?: string;
  explanation?: string;
  concept?: string;
};

export type RandomQuizResponse = {
  questions: QuizQuestionPayload[];
  count: number;
  exhausted: boolean;
  category?: QuizCategory;
};

export type QuizCategory =
  | "all"
  | "attempted"
  | "unattempted"
  | "incorrect"
  | "unattempted_or_incorrect";

export type TopicSummary = {
  code: string;
  name: string;
  count: number;
};

export type QuestionListItem = {
  id: number;
  question_text: string;
  status: "Attempted" | "Unattempted" | "Incorrect";
  attempts: number;
  incorrect_attempts: number;
};

export type QuestionSearchMatch = "none" | "exact" | "similarity";

export type Statistics = {
  total_questions: number;
  approved_questions: number;
  questions_seen: number;
  questions_remaining: number;
  total_attempts: number;
  average_score: number;
  best_score: number;
  worst_score: number;
  accuracy_percent: number;
  topic_accuracy: Record<string, number>;
  status_counts?: Record<string, number>;
};

export type QuizAnswer = {
  question_id: number;
  selected_option: string;
};

export type QuizAttemptPayload = {
  answers: QuizAnswer[];
  questions: QuizQuestionPayload[];
};

export type QuizAttempt = {
  id: number;
  score: number;
  total_questions: number;
  percentage: number;
  duration_seconds: number;
  created_at: string;
  payload?: QuizAttemptPayload | null;
};

export type Bookmark = {
  id: number;
  question_id: number;
  question: QuizQuestionPayload & {
    question_text: string;
    correct_option: string;
    options: QuizOption[];
  };
};

export type QuizSubmitResponse = {
  attempt_id: number;
  score: number;
  total: number;
  percentage: number;
};

export type ImportHistoryItem = {
  id: number;
  filename: string;
  topic: string;
  status: "processing" | "completed" | "failed";
  total_questions: number;
  approved_questions: number;
  invalid_questions: number;
  error_message?: string | null;
  created_at: string;
};

export type InvalidImportItem = {
  id: number;
  question_text: string;
  options: QuizOption[];
  correct_option: string;
  explanation?: string | null;
  pdf_page?: number | null;
  parse_error?: string | null;
};

export type ImportResult = {
  questions_imported: number;
  approved_questions: number;
  pending_questions: number;
  invalid_questions: number;
  import_id?: number;
  invalid_items: Array<{
    question_text: string;
    pdf_page?: number | null;
    parse_error: string;
  }>;
  topic?: string;
};

const API_BASE_URL = (import.meta.env.VITE_API_URL ?? "").replace(/\/$/, "");

function apiUrl(path: string) {
  return `${API_BASE_URL}${path}`;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = getAuthToken();
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", "Bearer " + token);
  }
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let response: Response;
  try {
    response = await fetch(apiUrl(path), { ...init, headers });
  } catch {
    throw new Error("Unable to reach the quiz server. Check that the backend is running.");
  }

  if (!response.ok) {
    if (response.status === 401) {
      clearAuthToken();
      window.dispatchEvent(new Event("auth:expired"));
    }
    let detail = "Request failed.";
    const rawBody = await response.text();
    try {
      const body = JSON.parse(rawBody) as { detail?: string };
      detail = body.detail || detail;
    } catch {
      if (rawBody) detail = rawBody;
    }
    throw new Error(`${response.status}: ${detail}`);
  }

  return response.json() as Promise<T>;
}

export type AuthResponse = {
  access_token: string;
  token_type: string;
  user: CurrentUser;
};

export function login(username: string, password: string): Promise<AuthResponse> {
  return request("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
}

export function signup(username: string, password: string, email?: string): Promise<AuthResponse> {
  return request("/api/auth/signup", {
    method: "POST",
    body: JSON.stringify({ username, password, email: email || undefined }),
  });
}

export function fetchCurrentUser(): Promise<CurrentUser> {
  return request("/api/auth/me");
}

export function logout(): Promise<{ detail: string }> {
  return request("/api/auth/logout", { method: "POST" });
}

export function changePassword(currentPassword: string, newPassword: string): Promise<AuthResponse> {
  return request("/api/auth/change-password", {
    method: "POST",
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  });
}

export function revokeAllSessions(): Promise<{ detail: string }> {
  return request("/api/auth/sessions/revoke-all", { method: "POST" });
}

export function deactivateAccount(password: string): Promise<{ detail: string }> {
  return request("/api/auth/deactivate", {
    method: "POST",
    body: JSON.stringify({ password }),
  });
}

export function forgotPassword(username: string): Promise<{ detail: string; development_reset_token?: string }> {
  return request("/api/auth/forgot-password", {
    method: "POST",
    body: JSON.stringify({ username }),
  });
}

export function resetPassword(token: string, newPassword: string): Promise<{ detail: string }> {
  return request("/api/auth/reset-password", {
    method: "POST",
    body: JSON.stringify({ token, new_password: newPassword }),
  });
}

export function requestEmailVerification(): Promise<{ detail: string; development_verification_token?: string }> {
  return request("/api/auth/email-verification/request", { method: "POST" });
}

export function confirmEmailVerification(token: string): Promise<{ detail: string }> {
  return request("/api/auth/email-verification/confirm", {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

export function fetchUsers(): Promise<{ items: CurrentUser[] }> {
  return request("/api/auth/users");
}

export function updateUserRole(userId: number, role: "student" | "teacher"): Promise<CurrentUser> {
  return request("/api/auth/users/" + userId + "/role", {
    method: "PATCH",
    body: JSON.stringify({ role }),
  });
}

export function updateUserStatus(userId: number, isActive: boolean): Promise<CurrentUser> {
  return request("/api/auth/users/" + userId + "/status", {
    method: "PATCH",
    body: JSON.stringify({ is_active: isActive }),
  });
}

export function fetchRandomQuiz(count = 10, category: QuizCategory = "all"): Promise<RandomQuizResponse> {
  return request(`/api/quiz/random?count=${count}&category=${encodeURIComponent(category)}`);
}

export function fetchTopicQuiz(topicCode: string, count = 10, category: QuizCategory = "all"): Promise<RandomQuizResponse> {
  return request(`/api/quiz/topic/${encodeURIComponent(topicCode)}?count=${count}&category=${encodeURIComponent(category)}`);
}

export function submitQuiz(payload: {
  answers: QuizAnswer[];
  duration_seconds: number;
  submission_id: string;
  questions: QuizQuestionPayload[];
}): Promise<QuizSubmitResponse> {
  return request("/api/quiz/submit", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchTopics(): Promise<TopicSummary[]> {
  return request("/api/topics");
}

export function fetchQuestions(
  category: QuizCategory = "all",
  search = "",
  page = 1,
  perPage = 20,
): Promise<{
  items: QuestionListItem[];
  total: number;
  category: QuizCategory;
  search?: string | null;
  match_type?: QuestionSearchMatch;
  page: number;
  per_page: number;
  total_pages: number;
}> {
  const params = new URLSearchParams({
    category,
    page: String(page),
    per_page: String(perPage),
  });
  if (search.trim()) params.set("search", search.trim());
  return request(`/api/questions?${params.toString()}`);
}

export function fetchQuestion(questionId: number): Promise<QuizQuestionPayload> {
  return request(`/api/questions/${questionId}`);
}

export function deleteQuestion(questionId: number): Promise<{ detail: string }> {
  return request(`/api/admin/question/${questionId}`, { method: "DELETE" });
}

export function fetchStatistics(): Promise<Statistics> {
  return request("/api/statistics");
}

export function fetchAttempts(): Promise<{ items: QuizAttempt[] }> {
  return request("/api/quiz/attempts");
}

export function fetchAttempt(attemptId: string | number): Promise<QuizAttempt> {
  return request(`/api/quiz/review/${attemptId}`);
}

export function fetchBookmarks(query = ""): Promise<{
  items: Bookmark[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
}> {
  const suffix = query ? `?q=${encodeURIComponent(query)}` : "";
  return request(`/api/bookmarks${suffix}`);
}

export function deleteBookmark(bookmarkId: number): Promise<{ detail: string }> {
  return request(`/api/bookmarks/${bookmarkId}`, { method: "DELETE" });
}

export function fetchImportHistory(): Promise<{ items: ImportHistoryItem[] }> {
  return request("/api/import/history");
}

export function fetchInvalidImportQuestions(importId: number): Promise<{ items: InvalidImportItem[] }> {
  return request("/api/import/" + importId + "/invalid");
}

export function importPdf(file: File, topic = "ALL", approve = true): Promise<ImportResult> {
  const body = new FormData();
  body.append("file", file);
  body.append("topic", topic);
  body.append("approve", String(approve));
  return request<{
    questions_imported: number;
    approved_questions: number;
    pending_questions: number;
    invalid_questions: number;
    import_id?: number;
    invalid_items: Array<{
      question_text: string;
      pdf_page?: number | null;
      parse_error: string;
    }>;
    topic?: string;
  }>("/api/import", {
    method: "POST",
    body,
  });
}
