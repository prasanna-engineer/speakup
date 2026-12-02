// DashboardPage.tsx — Your progress at a glance.

import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { api } from "../api";
import { useAuth } from "../auth";
import { Card, ErrorText } from "../components/ui";

export default function DashboardPage() {
  const { user } = useAuth();

  // useQuery calls api.stats() and gives us data / isLoading / error.
  // queryKey is the cache name. Other pages can "invalidate" it to force a refresh.
  const { data: stats, isLoading, error } = useQuery({ queryKey: ["stats"], queryFn: api.stats });

  const tiles = [
    { label: "Due for review", value: stats?.due_today, hint: "Review them now" },
    { label: "Words learning", value: stats?.learning, hint: `of ${stats?.total_words ?? "…"} available` },
    { label: "Mastered", value: stats?.mastered, hint: "Remembered for 3+ weeks" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Hello, {user?.display_name} 👋</h1>
        <p className="text-slate-500">Level {user?.level}. A few minutes every day works better than one long session.</p>
      </div>

      <ErrorText error={error} />

      {/* The ?ask= part makes the tutor page send this question automatically. */}
      <Link
        to={`/tutor?ask=${encodeURIComponent("What should I study today?")}`}
        className="flex items-center justify-between gap-4 rounded-2xl border border-brand-500/40 bg-brand-50 p-5 hover:border-brand-500 dark:bg-brand-700/15"
      >
        <div>
          <p className="font-serif text-lg font-semibold text-brand-700 dark:text-brand-100">✨ Today's plan</p>
          <p className="text-sm text-slate-600 dark:text-slate-300">Ask your AI tutor what to study today, based on your progress.</p>
        </div>
        <span className="text-brand-700 dark:text-brand-100">→</span>
      </Link>

      <div className="grid gap-4 sm:grid-cols-3">
        {/* .map turns each item of the array into a piece of UI. `key` helps React track them. */}
        {tiles.map((t) => (
          <Card key={t.label}>
            <p className="text-sm text-slate-500">{t.label}</p>
            <p className="mt-1 font-serif text-3xl font-semibold">{isLoading ? "…" : t.value}</p>
            <p className="mt-1 text-xs text-slate-400">{t.hint}</p>
          </Card>
        ))}
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Link to="/review" className="rounded-2xl bg-brand-600 p-6 text-white shadow-sm hover:bg-brand-700">
          <p className="text-lg font-semibold">Start review →</p>
          <p className="text-sm text-brand-100">Flashcards that are due today</p>
        </Link>
        <Link to="/vocabulary" className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm hover:border-brand-500 dark:border-slate-800 dark:bg-slate-900">
          <p className="text-lg font-semibold">Learn new words →</p>
          <p className="text-sm text-slate-500">Browse words by topic</p>
        </Link>
        <Link to="/quiz" className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm hover:border-brand-500 dark:border-slate-800 dark:bg-slate-900">
          <p className="text-lg font-semibold">Take a quiz →</p>
          <p className="text-sm text-slate-500">Test what you know</p>
        </Link>
      </div>
    </div>
  );
}
