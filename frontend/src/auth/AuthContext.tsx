import { createContext, useContext, useEffect, useMemo, useState } from "react";
import {
  clearAuthToken,
  getAuthToken,
  setAuthToken,
  type CurrentUser,
} from "../utils/auth";
import {
  fetchCurrentUser,
  changePassword as changePasswordRequest,
  login as loginRequest,
  logout as logoutRequest,
  revokeAllSessions as revokeAllSessionsRequest,
  signup as signupRequest,
} from "../utils/api";

type AuthContextValue = {
  user: CurrentUser | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<CurrentUser>;
  signup: (username: string, password: string, email?: string) => Promise<CurrentUser>;
  changePassword: (currentPassword: string, newPassword: string) => Promise<CurrentUser>;
  revokeAllSessions: () => Promise<void>;
  logout: () => Promise<void>;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<CurrentUser | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const handleExpired = () => {
      clearAuthToken();
      setUser(null);
    };
    window.addEventListener("auth:expired", handleExpired);

    const token = getAuthToken();
    if (!token) {
      setLoading(false);
      return () => window.removeEventListener("auth:expired", handleExpired);
    }

    void fetchCurrentUser()
      .then(setUser)
      .catch(() => {
        clearAuthToken();
        setUser(null);
      })
      .finally(() => setLoading(false));

    return () => window.removeEventListener("auth:expired", handleExpired);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      loading,
      async login(username, password) {
        const result = await loginRequest(username, password);
        setAuthToken(result.access_token);
        setUser(result.user);
        return result.user;
      },
      async signup(username, password, email) {
        const result = await signupRequest(username, password, email);
        setAuthToken(result.access_token);
        setUser(result.user);
        return result.user;
      },
      async changePassword(currentPassword, newPassword) {
        const result = await changePasswordRequest(currentPassword, newPassword);
        setAuthToken(result.access_token);
        setUser(result.user);
        return result.user;
      },
      async revokeAllSessions() {
        await revokeAllSessionsRequest();
        clearAuthToken();
        setUser(null);
      },
      async logout() {
        try {
          if (getAuthToken()) await logoutRequest();
        } finally {
          clearAuthToken();
          setUser(null);
        }
      },
    }),
    [loading, user],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
