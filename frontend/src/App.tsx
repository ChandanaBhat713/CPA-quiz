import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import BookmarksPage from "./pages/BookmarksPage";
import DashboardPage from "./pages/DashboardPage";
import HistoryPage from "./pages/HistoryPage";
import ImportPage from "./pages/ImportPage";
import QuestionsPage from "./pages/QuestionsPage";
import QuizPage from "./pages/QuizPage";
import QuizSetupPage from "./pages/QuizSetupPage";
import ReviewPage from "./pages/ReviewPage";
import StatisticsPage from "./pages/StatisticsPage";

export default function App() {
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
        <Route path="/import" element={<ImportPage />} />
        <Route path="/statistics" element={<StatisticsPage />} />
      </Routes>
    </Layout>
  );
}
