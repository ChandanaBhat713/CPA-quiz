export type UserRole = "student" | "teacher" | "admin";

export type CurrentUser = {
  id: number;
  username: string;
  role: UserRole;
  email?: string | null;
  email_verified?: boolean;
  is_active?: boolean;
  created_at?: string;
};

export const AUTH_TOKEN_KEY = "apex-learn.access-token";

export function getAuthToken() {
  return window.localStorage.getItem(AUTH_TOKEN_KEY);
}

export function setAuthToken(token: string) {
  window.localStorage.setItem(AUTH_TOKEN_KEY, token);
}

export function clearAuthToken() {
  window.localStorage.removeItem(AUTH_TOKEN_KEY);
}
