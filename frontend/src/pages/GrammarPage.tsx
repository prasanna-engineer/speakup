// GrammarPage.tsx — The list of grammar lessons, plus a link to the AI sentence checker.

import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { grammarApi } from "../api";
import { Card, ErrorText } from "../components/ui";

export default function GrammarPage() {
  const { data: lessons, isLoading, error } = useQuery({ queryKey: ["lessons"], queryFn: grammarApi.lessons });

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Grammar</h1>

      <Link
        to="/grammar/check"
        className="block rounded-2xl bg-brand-600 p-6 text-white shadow-sm hover:bg-brand-700"
      >
        <p className="text-lg font-semibold">✍️ Check my sentence →</p>
        <p className="text-sm text-brand-100">Write any sentence and AI will correct it and explain each mistake.</p>
      </Link>

      <ErrorText error={error} />
      {isLoading && <p className="text-slate-500">Loading lessons…</p>}

      <div className="grid gap-4 sm:grid-cols-2">
        {lessons?.map((l) => {
          const done = l.total_exercises > 0 && l.solved_exercises === l.total_exercises;
          // Progress as a percentage, for the bar's width
          const percent = l.total_exercises ? Math.round((l.solved_exercises / l.total_exercises) * 100) : 0;
          return (
            <Link key={l.slug} to={`/grammar/${l.slug}`} className="group">
              <Card className="h-full transition group-hover:border-brand-500">
                <div className="flex items-center justify-between">
                  <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium dark:bg-slate-800">{l.level}</span>
                  {done && <span className="text-xs font-medium text-green-600 dark:text-green-400">✓ Complete</span>}
                </div>
                <h2 className="mt-2 text-lg font-semibold">{l.title}</h2>
                <p className="text-sm text-slate-500">{l.summary}</p>
                <div className="mt-4 h-2 rounded-full bg-slate-100 dark:bg-slate-800">
                  <div className="h-2 rounded-full bg-brand-600" style={{ width: `${percent}%` }} />
                </div>
                <p className="mt-1 text-xs text-slate-400">
                  {l.solved_exercises} of {l.total_exercises} exercises correct
                </p>
              </Card>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
