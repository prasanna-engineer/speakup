// App.tsx — The page layout (top bar) and the list of pages ("routes").

import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import type { ReactNode } from "react";

import { useAuth } from "./auth";
import AuthPage from "./pages/AuthPage";
import DashboardPage from "./pages/DashboardPage";
import VocabularyPage from "./pages/VocabularyPage";
import ReviewPage from "./pages/ReviewPage";
import QuizPage from "./pages/QuizPage";
import GrammarPage from "./pages/GrammarPage";
import LessonPage from "./pages/LessonPage";
import CheckerPage from "./pages/CheckerPage";
import SpeakingPage from "./pages/SpeakingPage";
import ReadAloudPage from "./pages/ReadAloudPage";
import ConversationPage from "./pages/ConversationPage";
import TutorPage from "./pages/TutorPage";

// Shows the page only when logged in; otherwise sends you to /login.
function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <p className="p-8 text-center text-slate-500">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  return <>{children}</>; // <>...</> is a "fragment": a wrapper that adds no HTML
}

function NavBar() {
  const { user, logout } = useAuth();
  if (!user) return null; // No menu on the login page

  // NavLink gives us `isActive` so the current page's link looks highlighted.
  const link = ({ isActive }: { isActive: boolean }) =>
    `rounded-lg px-3 py-2 text-sm font-medium ${
      isActive
        ? "bg-brand-100 text-brand-700 dark:bg-brand-700/30 dark:text-brand-100"
        : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
    }`;

  return (
    <header className="border-b border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      <nav className="mx-auto flex max-w-4xl flex-wrap items-center gap-1 px-4 py-3">
        <span className="mr-4 font-serif text-xl font-semibold text-brand-600">SpeakUp</span>
        <NavLink to="/" end className={link}>Dashboard</NavLink>
        <NavLink to="/vocabulary" className={link}>Vocabulary</NavLink>
        <NavLink to="/review" className={link}>Review</NavLink>
        <NavLink to="/quiz" className={link}>Quiz</NavLink>
        <NavLink to="/grammar" className={link}>Grammar</NavLink>
        <NavLink to="/speaking" className={link}>Speaking</NavLink>
        <NavLink to="/tutor" className={link}>Tutor</NavLink>
        <button onClick={logout} className="ml-auto text-sm text-slate-500 hover:text-slate-800 dark:hover:text-slate-200">
          Log out
        </button>
      </nav>
    </header>
  );
}

export default function App() {
  return (
    <>
      <NavBar />
      <main className="mx-auto max-w-4xl px-4 py-8">
        {/* Routes picks the ONE page whose path matches the browser address */}
        <Routes>
          <Route path="/login" element={<AuthPage mode="login" />} />
          <Route path="/register" element={<AuthPage mode="register" />} />
          <Route path="/" element={<RequireAuth><DashboardPage /></RequireAuth>} />
          <Route path="/vocabulary" element={<RequireAuth><VocabularyPage /></RequireAuth>} />
          <Route path="/review" element={<RequireAuth><ReviewPage /></RequireAuth>} />
          <Route path="/quiz" element={<RequireAuth><QuizPage /></RequireAuth>} />
          <Route path="/grammar" element={<RequireAuth><GrammarPage /></RequireAuth>} />
          {/* A fixed path like /grammar/check wins over a :slug pattern, so this order is safe */}
          <Route path="/grammar/check" element={<RequireAuth><CheckerPage /></RequireAuth>} />
          <Route path="/grammar/:slug" element={<RequireAuth><LessonPage /></RequireAuth>} />
          <Route path="/speaking" element={<RequireAuth><SpeakingPage /></RequireAuth>} />
          <Route path="/speaking/read" element={<RequireAuth><ReadAloudPage /></RequireAuth>} />
          <Route path="/speaking/chat/:id" element={<RequireAuth><ConversationPage /></RequireAuth>} />
          <Route path="/tutor" element={<RequireAuth><TutorPage /></RequireAuth>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  );
}
