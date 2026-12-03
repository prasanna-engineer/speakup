// WritingPage.tsx — Writing tasks and your past writing.

import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { writingApi } from "../api";
import { Card, ErrorText } from "../components/ui";

export default function WritingPage() {
  const prompts = useQuery({ queryKey: ["writing-prompts"], queryFn: writingApi.prompts });
  const history = useQuery({ queryKey: ["writing-history"], queryFn: writingApi.submissions });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Writing</h1>
        <p className="text-slate-500">Choose a task, write your answer, and get detailed AI feedback with corrections.</p>
      </div>

      <ErrorText error={prompts.error ?? history.error} />

      <div className="grid gap-4 sm:grid-cols-2">
        {prompts.data?.map((p) => (
          <Link key={p.slug} to={`/writing/${p.slug}`} className="group">
            <Card className="h-full transition group-hover:border-brand-500">
              <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium dark:bg-slate-800">{p.level}</span>
              <h2 className="mt-2 text-lg font-semibold">{p.title}</h2>
              <p className="text-sm text-slate-500">{p.prompt}</p>
              <p className="mt-2 text-xs text-slate-400">{p.min_words}–{p.max_words} words</p>
            </Card>
          </Link>
        ))}
      </div>

      {!!history.data?.length && (
        <section className="space-y-3">
          <h2 className="text-xl font-semibold">Your writing</h2>
          {history.data.map((s) => (
            <Card key={s.id} className="flex flex-wrap items-center justify-between gap-2 p-4">
              <div>
                <p className="font-medium">{s.prompt_title}</p>
                <p className="text-xs text-slate-500">{new Date(s.created_at).toLocaleString()}</p>
              </div>
              <span className="rounded-full bg-brand-50 px-3 py-1 text-sm font-medium text-brand-700 dark:bg-brand-700/20 dark:text-brand-100">
                {s.feedback.score}/10 · {s.feedback.cefr_estimate}
              </span>
            </Card>
          ))}
        </section>
      )}
    </div>
  );
}
