import { Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { AuthProvider, useAuth } from "./auth/AuthContext";
import Layout from "./components/Layout";
import AdminUsersPage from "./pages/AdminUsersPage";
import BookmarksPage from "./pages/BookmarksPage";
import DashboardPage from "./pages/DashboardPage";
import HistoryPage from "./pages/HistoryPage";
import ImportPage from "./pages/ImportPage";
import QuestionsPage from "./pages/QuestionsPage";
import QuizPage from "./pages/QuizPage";
import QuizSetupPage from "./pages/QuizSetupPage";
import ReviewPage from "./pages/ReviewPage";
import StatisticsPage from "./pages/StatisticsPage";
import LoginPage from "./pages/LoginPage";
import SignupPage from "./pages/SignupPage";
import ForgotPasswordPage from "./pages/ForgotPasswordPage";
import ResetPasswordPage from "./pages/ResetPasswordPage";
import SecurityPage from "./pages/SecurityPage";
import VerifyEmailPage from "./pages/VerifyEmailPage";
import type { UserRole } from "./utils/auth";

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignupPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />
        <Route path="/verify-email" element={<VerifyEmailPage />} />
        <Route path="*" element={<ProtectedApp />} />
      </Routes>
    </AuthProvider>
  );
}

function ProtectedApp() {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return <div className="flex min-h-screen items-center justify-center bg-slate-950 text-slate-300">Loading your account...</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/questions" element={<QuestionsPage />} />
        <Route path="/quiz/setup" element={<QuizSetupPage />} />
        <Route path="/quiz" element={<QuizPage />} />
        <Route path="/review" element={<ReviewPage />} />
        <Route path="/review/:attemptId" element={<ReviewPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/bookmarks" element={<BookmarksPage />} />
        <Route path="/import" element={<RoleGuard roles={["teacher", "admin"]}><ImportPage /></RoleGuard>} />
        <Route path="/statistics" element={<StatisticsPage />} />
        <Route path="/account/security" element={<SecurityPage />} />
        <Route path="/admin/users" element={<RoleGuard roles={["admin"]}><AdminUsersPage /></RoleGuard>} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
    </Layout>
  );
}

function RoleGuard({ roles, children }: { roles: UserRole[]; children: React.ReactNode }) {
  const { user } = useAuth();
  if (user && roles.includes(user.role)) return <>{children}</>;

  return (
    <div className="flex min-h-[60vh] items-center justify-center">
      <div className="max-w-md rounded-3xl border border-rose-400/20 bg-rose-500/10 p-8 text-center">
        <p className="text-sm font-semibold uppercase tracking-wide text-rose-300">Access restricted</p>
        <h2 className="mt-3 text-2xl font-semibold text-white">You do not have permission to view this page.</h2>
        <p className="mt-3 text-sm text-slate-400">
          This feature is available to {roles.map((role) => role[0].toUpperCase() + role.slice(1)).join(" or ")} accounts.
        </p>
        <Link to="/dashboard" className="mt-6 inline-flex rounded-xl bg-emerald-500 px-4 py-2 text-sm font-semibold text-white transition hover:bg-emerald-400">
          Back to dashboard
        </Link>
      </div>
    </div>
  );
}
