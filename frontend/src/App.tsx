// App.tsx — The page layout (top bar) and the list of pages ("routes").

import { Link, NavLink, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { useEffect, type ReactNode } from "react";

import { progressApi } from "./api";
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
import ListeningPage from "./pages/ListeningPage";
import ReadingPage from "./pages/ReadingPage";
import TextPage from "./pages/TextPage";
import WritingPage from "./pages/WritingPage";
import WritingTaskPage from "./pages/WritingTaskPage";
import ProfilePage from "./pages/ProfilePage";
import PlacementPage from "./pages/PlacementPage";
import BadgeToast from "./components/BadgeToast";
import LandingPage from "./pages/LandingPage";
import { ForgotPasswordPage, ResetPasswordPage } from "./pages/PasswordPages";
import { ThemeToggle } from "./components/ThemeControls";

// Shows the page only when logged in; otherwise sends you to /login.
// New users are sent to the placement test first (they can skip it there).
function RequireAuth({ children }: { children: ReactNode }) {
  const { user, loading } = useAuth();
  const location = useLocation();
  if (loading) return <p className="p-8 text-center text-slate-500">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  if (!user.placement_done && location.pathname !== "/placement") return <Navigate to="/placement" replace />;
  return <>{children}</>; // <>...</> is a "fragment": a wrapper that adds no HTML
}

// The main sections, in menu order.
const SECTIONS = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/vocabulary", label: "Vocabulary" },
  { to: "/grammar", label: "Grammar" },
  { to: "/speaking", label: "Speaking" },
  { to: "/listening", label: "Listening" },
  { to: "/reading", label: "Reading" },
  { to: "/writing", label: "Writing" },
  { to: "/tutor", label: "Tutor" },
];

function NavBar() {
  const { user, logout } = useAuth();
  const location = useLocation();
  // On small screens the menu scrolls sideways; keep the current section visible.
  // NavLink marks the active link with aria-current="page".
  // Runs when the page changes AND when the user loads (before that, the menu isn't drawn yet).
  useEffect(() => {
    document.querySelector('nav[aria-label="Main"] [aria-current="page"]')?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }, [location.pathname, user]);
  // The streak in the top bar. Same query key as the dashboard, so they share one request.
  const { data: progress } = useQuery({ queryKey: ["progress"], queryFn: progressApi.summary, enabled: !!user?.placement_done });
  if (!user) return null; // No menu on the login page

  // NavLink gives us `isActive` so the current page's link looks highlighted.
  const link = ({ isActive }: { isActive: boolean }) =>
    `shrink-0 rounded-lg px-3 py-2 text-sm font-medium ${
      isActive
        ? "bg-brand-100 text-brand-700 dark:bg-brand-700/30 dark:text-brand-100"
        : "text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
    }`;

  return (
    <header className="border-b border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
      <div className="mx-auto max-w-4xl px-4">
        <div className="flex items-center gap-3 pt-3">
          <Link to="/" className="mr-auto font-serif text-xl font-semibold text-brand-600">SpeakUp</Link>
          {progress && (
            <span className="text-sm font-medium" title="Days in a row with practice">
              🔥 {progress.streak}
            </span>
          )}
          <ThemeToggle />
          <NavLink to="/profile" className={link} title="Your profile">
            👤 {user.display_name}
          </NavLink>
          <button onClick={logout} className="text-sm text-slate-500 hover:text-slate-800 dark:hover:text-slate-200">
            Log out
          </button>
        </div>
        {/* On small screens this row scrolls sideways instead of wrapping onto many lines. */}
        <nav className="-mx-1 flex gap-1 overflow-x-auto px-1 py-2" aria-label="Main">
          {SECTIONS.map((s) => (
            <NavLink key={s.to} to={s.to} end={s.end} className={link}>{s.label}</NavLink>
          ))}
        </nav>
      </div>
    </header>
  );
}

// A tiny helper so every protected route reads as one short line.
const protect = (page: ReactNode) => <RequireAuth>{page}</RequireAuth>;

export default function App() {
  const { user, loading } = useAuth();
  const location = useLocation();

  // Visitors (not logged in) see the public landing page at "/". It has its own
  // full-width layout and top bar, so we return it instead of the normal app layout.
  // Logged-in users get their dashboard at "/" as before.
  if (!loading && !user && location.pathname === "/") return <LandingPage />;

  return (
    <>
      <NavBar />
      <main className="mx-auto max-w-4xl px-4 py-8">
        {/* Routes picks the ONE page whose path matches the browser address */}
        <Routes>
          <Route path="/login" element={<AuthPage mode="login" />} />
          <Route path="/register" element={<AuthPage mode="register" />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
          <Route path="/placement" element={protect(<PlacementPage />)} />
          <Route path="/" element={protect(<DashboardPage />)} />
          <Route path="/profile" element={protect(<ProfilePage />)} />
          <Route path="/vocabulary" element={protect(<VocabularyPage />)} />
          <Route path="/review" element={protect(<ReviewPage />)} />
          <Route path="/quiz" element={protect(<QuizPage />)} />
          <Route path="/grammar" element={protect(<GrammarPage />)} />
          {/* A fixed path like /grammar/check wins over a :slug pattern, so this order is safe */}
          <Route path="/grammar/check" element={protect(<CheckerPage />)} />
          <Route path="/grammar/:slug" element={protect(<LessonPage />)} />
          <Route path="/speaking" element={protect(<SpeakingPage />)} />
          <Route path="/speaking/read" element={protect(<ReadAloudPage />)} />
          <Route path="/speaking/chat/:id" element={protect(<ConversationPage />)} />
          <Route path="/listening" element={protect(<ListeningPage />)} />
          <Route path="/listening/:slug" element={protect(<TextPage kind="listening" />)} />
          <Route path="/reading" element={protect(<ReadingPage />)} />
          <Route path="/reading/:slug" element={protect(<TextPage kind="reading" />)} />
          <Route path="/writing" element={protect(<WritingPage />)} />
          <Route path="/writing/:slug" element={protect(<WritingTaskPage />)} />
          <Route path="/tutor" element={protect(<TutorPage />)} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      <BadgeToast />
    </>
  );
}
