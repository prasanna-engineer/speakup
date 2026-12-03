// ProfilePage.tsx — Your settings, total XP and every badge.

import { useState, type FormEvent } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { api, progressApi, type Level } from "../api";
import { useAuth } from "../auth";
import { AppearanceSettings } from "../components/ThemeControls";
import { ChangePassword, DeleteAccount } from "../components/AccountSecurity";
import { Button, Card, ErrorText } from "../components/ui";

const LEVELS: { value: Level; label: string }[] = [
  { value: "A1", label: "A1 · Beginner" },
  { value: "A2", label: "A2 · Elementary" },
  { value: "B1", label: "B1 · Intermediate" },
  { value: "B2", label: "B2 · Upper intermediate" },
  { value: "C1", label: "C1 · Advanced" },
];
const GOALS = [
  { xp: 10, label: "Relaxed (10 XP)" },
  { xp: 30, label: "Regular (30 XP)" },
  { xp: 50, label: "Serious (50 XP)" },
  { xp: 100, label: "Intense (100 XP)" },
];

export default function ProfilePage() {
  const { user, setUser } = useAuth();
  const progress = useQuery({ queryKey: ["progress"], queryFn: progressApi.summary });

  // The form starts with the current values. `user!` = "I'm sure user isn't null here" (the page needs login).
  const [name, setName] = useState(user!.display_name);
  const [level, setLevel] = useState<Level>(user!.level);
  const [goal, setGoal] = useState(user!.daily_goal_xp);
  const [showOnBoard, setShowOnBoard] = useState(user!.show_on_leaderboard);

  const save = useMutation({
    mutationFn: () => api.updateMe({ display_name: name, level, daily_goal_xp: goal, show_on_leaderboard: showOnBoard }),
    onSuccess: setUser, // Update the name in the top bar etc. straight away
  });

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    save.mutate();
  }

  const input =
    "mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100 dark:border-slate-700 dark:bg-slate-950";

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Your profile</h1>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <form onSubmit={handleSubmit} className="space-y-4">
            <h2 className="text-lg font-semibold">Settings</h2>
            <label className="block text-sm font-medium">
              Name
              <input className={input} value={name} onChange={(e) => setName(e.target.value)} required maxLength={100} />
            </label>
            <label className="block text-sm font-medium">
              English level
              <select className={input} value={level} onChange={(e) => setLevel(e.target.value as Level)}>
                {LEVELS.map((l) => <option key={l.value} value={l.value}>{l.label}</option>)}
              </select>
            </label>
            <label className="block text-sm font-medium">
              Daily goal
              <select className={input} value={goal} onChange={(e) => setGoal(Number(e.target.value))}>
                {GOALS.map((g) => <option key={g.xp} value={g.xp}>{g.label}</option>)}
              </select>
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={showOnBoard} onChange={(e) => setShowOnBoard(e.target.checked)} className="accent-brand-600" />
              Show my name on the weekly leaderboard
            </label>
            <ErrorText error={save.error} />
            <div className="flex items-center gap-3">
              <Button type="submit" disabled={save.isPending}>{save.isPending ? "Saving…" : "Save"}</Button>
              {save.isSuccess && <span className="text-sm text-green-700 dark:text-green-400">✓ Saved</span>}
            </div>
            <p className="text-sm text-slate-500">
              Not sure about your level? <Link to="/placement" className="text-brand-600 hover:underline">Take the placement test</Link>.
            </p>
          </form>
        </Card>

        <Card>
          <h2 className="text-lg font-semibold">Your stats</h2>
          {progress.data && (
            <dl className="mt-3 grid grid-cols-3 gap-2 text-center">
              <div><dt className="text-xs text-slate-500">Total XP</dt><dd className="font-serif text-2xl font-semibold">{progress.data.total_xp}</dd></div>
              <div><dt className="text-xs text-slate-500">This week</dt><dd className="font-serif text-2xl font-semibold">{progress.data.week_xp}</dd></div>
              <div><dt className="text-xs text-slate-500">Streak</dt><dd className="font-serif text-2xl font-semibold">🔥 {progress.data.streak}</dd></div>
            </dl>
          )}
          <p className="mt-4 text-sm text-slate-500">{user!.email}</p>

          <h2 className="mt-6 text-lg font-semibold">Appearance</h2>
          <div className="mt-3">
            <AppearanceSettings />
          </div>
        </Card>
      </div>

      <Card className="space-y-6">
        <h2 className="text-lg font-semibold">Security</h2>
        <ChangePassword />
        <hr className="border-slate-200 dark:border-slate-800" />
        <DeleteAccount />
      </Card>

      <section>
        <h2 className="mb-3 text-lg font-semibold">Badges</h2>
        <ErrorText error={progress.error} />
        <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-3">
          {progress.data?.badges.map((b) => (
            <Card key={b.key} className={`flex items-center gap-3 p-4 ${b.earned_at ? "" : "opacity-50 grayscale"}`}>
              <span className="text-3xl" aria-hidden>{b.emoji}</span>
              <div>
                <p className="font-semibold">{b.name}</p>
                <p className="text-xs text-slate-500">{b.description}</p>
                <p className="mt-1 text-xs text-slate-400">
                  {b.earned_at ? `Earned ${new Date(b.earned_at).toLocaleDateString()}` : "Not earned yet"}
                </p>
              </div>
            </Card>
          ))}
        </div>
      </section>
    </div>
  );
}
