// DashboardPage.tsx — Your progress at a glance.

import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { api, progressApi } from "../api";
import { useAuth } from "../auth";
import { Card, ErrorText } from "../components/ui";

export default function DashboardPage() {
  const { user } = useAuth();

  // useQuery calls the API and gives us data / isLoading / error.
  // queryKey is the cache name. Other pages can "invalidate" it to force a refresh.
  const { data: stats, isLoading, error } = useQuery({ queryKey: ["stats"], queryFn: api.stats });
  const progress = useQuery({ queryKey: ["progress"], queryFn: progressApi.summary });
  const board = useQuery({ queryKey: ["leaderboard"], queryFn: progressApi.leaderboard });

  const p = progress.data;
  const goalPercent = p ? Math.min(100, Math.round((p.today_xp / p.daily_goal_xp) * 100)) : 0;
  const goalDone = p ? p.today_xp >= p.daily_goal_xp : false;
  const earned = p?.badges.filter((b) => b.earned_at) ?? [];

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

      <ErrorText error={error ?? progress.error} />

      {/* Today's goal and streak */}
      {p && (
        <Card className="space-y-3">
          <div className="flex flex-wrap items-end justify-between gap-2">
            <div>
              <p className="text-sm text-slate-500">Today's goal</p>
              <p className="font-serif text-2xl font-semibold">
                {p.today_xp} <span className="text-base font-normal text-slate-500">/ {p.daily_goal_xp} XP</span>
              </p>
            </div>
            <div className="flex gap-6 text-right">
              <div>
                <p className="font-serif text-2xl font-semibold">🔥 {p.streak}</p>
                <p className="text-xs text-slate-500">day streak</p>
              </div>
              <div>
                <p className="font-serif text-2xl font-semibold">{p.total_xp}</p>
                <p className="text-xs text-slate-500">total XP</p>
              </div>
            </div>
          </div>
          <div className="h-3 rounded-full bg-slate-100 dark:bg-slate-800" role="progressbar" aria-valuenow={goalPercent} aria-valuemin={0} aria-valuemax={100} aria-label="Daily goal">
            <div className={`h-3 rounded-full ${goalDone ? "bg-green-600" : "bg-brand-600"}`} style={{ width: `${goalPercent}%` }} />
          </div>
          <p className="text-sm text-slate-500">
            {goalDone ? "🎉 Goal reached! Anything more is a bonus." : p.today_xp === 0 && p.streak > 0
              ? "Practise today to keep your streak going!"
              : `${p.daily_goal_xp - p.today_xp} XP to go. Every review, answer and chat counts.`}
          </p>
        </Card>
      )}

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

      <div className="grid gap-4 sm:grid-cols-2">
        {/* Badges */}
        <Card>
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold">Badges</h2>
            <Link to="/profile" className="text-sm text-brand-600 hover:underline">See all →</Link>
          </div>
          {earned.length ? (
            <div className="mt-3 flex flex-wrap gap-2">
              {earned.map((b) => (
                <span key={b.key} title={b.description} className="rounded-full bg-slate-100 px-3 py-1 text-sm dark:bg-slate-800">
                  {b.emoji} {b.name}
                </span>
              ))}
            </div>
          ) : (
            <p className="mt-2 text-sm text-slate-500">Earn your first badge by doing any practice today.</p>
          )}
        </Card>

        {/* Weekly leaderboard */}
        <Card>
          <h2 className="text-lg font-semibold">This week's top learners</h2>
          {board.data?.rows.length ? (
            <ol className="mt-3 space-y-1">
              {board.data.rows.map((r) => (
                <li key={r.rank} className={`flex justify-between rounded-lg px-2 py-1 text-sm ${r.is_me ? "bg-brand-50 font-semibold dark:bg-brand-700/20" : ""}`}>
                  <span>{r.rank}. {r.display_name}{r.is_me && " (you)"}</span>
                  <span className="text-slate-500">{r.xp} XP</span>
                </li>
              ))}
            </ol>
          ) : (
            <p className="mt-2 text-sm text-slate-500">No one has earned XP this week yet. Be the first!</p>
          )}
          {board.data && board.data.my_rank && board.data.my_rank > 10 && (
            <p className="mt-2 text-sm text-slate-500">You're number {board.data.my_rank} this week.</p>
          )}
        </Card>
      </div>
    </div>
  );
}
