// WritingTaskPage.tsx — Write an answer to one task and get AI feedback.

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";

import { writingApi, type WritingFeedback } from "../api";
import { Button, Card, ErrorText } from "../components/ui";

const DRAFT_KEY = (slug: string) => `speakup_draft_${slug}`;

// Drafts are saved in this browser so a refresh doesn't lose your work. Always wrapped in try/catch.
function loadDraft(slug: string): string {
  try {
    return localStorage.getItem(DRAFT_KEY(slug)) ?? "";
  } catch {
    return "";
  }
}
function saveDraft(slug: string, text: string) {
  try {
    if (text) localStorage.setItem(DRAFT_KEY(slug), text);
    else localStorage.removeItem(DRAFT_KEY(slug));
  } catch {
    /* Not saved; that's fine */
  }
}

export default function WritingTaskPage() {
  const { slug = "" } = useParams();
  const queryClient = useQueryClient();
  const prompt = useQuery({ queryKey: ["writing-prompt", slug], queryFn: () => writingApi.prompt(slug) });
  const [text, setText] = useState(() => loadDraft(slug)); // A function here = run only once, on first draw

  const submit = useMutation({
    mutationFn: () => writingApi.submit(slug, text),
    onSuccess: () => {
      saveDraft(slug, ""); // Submitted: the draft isn't needed any more
      queryClient.invalidateQueries({ queryKey: ["writing-history"] });
    },
  });

  if (prompt.isLoading) return <p className="text-slate-500">Loading…</p>;
  if (prompt.error) return <ErrorText error={prompt.error} />;
  const p = prompt.data!;

  // Split on any spaces/new lines and drop empty pieces to count words.
  const words = text.trim() ? text.trim().split(/\s+/).length : 0;
  const tooShort = words < p.min_words;
  const tooLong = words > p.max_words;

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <Link to="/writing" className="text-sm text-brand-600 hover:underline">← Writing</Link>
      <div>
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium dark:bg-slate-800">{p.level}</span>
        <h1 className="mt-2 text-2xl font-semibold">{p.title}</h1>
      </div>

      <Card>
        <p className="leading-relaxed">{p.prompt}</p>
        <p className="mt-2 text-sm text-slate-500">Write {p.min_words}–{p.max_words} words.</p>
      </Card>

      {submit.data ? (
        <>
          <Card>
            <p className="text-xs uppercase tracking-wide text-slate-400">What you wrote</p>
            <p className="mt-2 whitespace-pre-wrap">{submit.data.text}</p>
          </Card>
          <FeedbackView feedback={submit.data.feedback} xp={submit.data.xp} />
          <div className="flex gap-2">
            <Button variant="secondary" onClick={() => { submit.reset(); setText(""); }}>Write it again</Button>
            <Link to="/writing"><Button>Another task →</Button></Link>
          </div>
        </>
      ) : (
        <>
          <textarea
            value={text}
            onChange={(e) => { setText(e.target.value); saveDraft(slug, e.target.value); }}
            rows={10}
            maxLength={3000}
            placeholder="Start writing here…"
            aria-label="Your writing"
            className="w-full rounded-2xl border border-slate-300 bg-white p-4 leading-relaxed outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100 dark:border-slate-700 dark:bg-slate-950"
          />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className={`text-sm ${tooShort || tooLong ? "text-amber-700 dark:text-amber-400" : "text-green-700 dark:text-green-400"}`}>
              {words} words {tooShort ? `(aim for at least ${p.min_words})` : tooLong ? `(a bit long: aim for ${p.max_words} or fewer)` : "✓"}
            </span>
            <Button disabled={submit.isPending || words < 3} onClick={() => submit.mutate()}>
              {submit.isPending ? "Reading your writing…" : "Get feedback"}
            </Button>
          </div>
          <ErrorText error={submit.error} />
        </>
      )}
    </div>
  );
}

function FeedbackView({ feedback, xp }: { feedback: WritingFeedback; xp: number }) {
  return (
    <Card className="space-y-5">
      <div className="flex flex-wrap items-center gap-4">
        <p className="font-serif text-5xl font-semibold text-brand-600">{feedback.score}<span className="text-2xl text-slate-400">/10</span></p>
        <div>
          <p className="font-medium">Level shown: {feedback.cefr_estimate}</p>
          <p className={`text-sm ${feedback.task_achieved ? "text-green-700 dark:text-green-400" : "text-amber-700 dark:text-amber-400"}`}>
            {feedback.task_achieved ? "✓ You answered the task" : "You didn't fully answer the task"}
          </p>
          {xp > 0 && <p className="text-sm text-green-700 dark:text-green-400">+{xp} XP</p>}
        </div>
      </div>
      <p>{feedback.summary}</p>

      {feedback.strengths.length > 0 && (
        <div>
          <h3 className="font-semibold">What you did well</h3>
          <ul className="mt-1 list-disc space-y-1 pl-5">{feedback.strengths.map((s, i) => <li key={i}>{s}</li>)}</ul>
        </div>
      )}

      {feedback.corrections.length > 0 && (
        <div>
          <h3 className="font-semibold">Corrections</h3>
          <ul className="mt-2 space-y-3">
            {feedback.corrections.map((c, i) => (
              <li key={i} className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/50">
                <p className="text-red-600 line-through dark:text-red-400">{c.original}</p>
                <p className="font-medium text-green-700 dark:text-green-400">✓ {c.better}</p>
                <p className="mt-1 text-sm text-slate-500">{c.explanation}</p>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div>
        <h3 className="font-semibold">An improved version</h3>
        <p className="mt-2 whitespace-pre-wrap rounded-lg bg-green-50 p-3 leading-relaxed dark:bg-green-900/20">{feedback.improved_version}</p>
      </div>

      {feedback.vocabulary_tips.length > 0 && (
        <div>
          <h3 className="font-semibold">Words to try next time</h3>
          <ul className="mt-1 list-disc space-y-1 pl-5">{feedback.vocabulary_tips.map((t, i) => <li key={i}>{t}</li>)}</ul>
        </div>
      )}
    </Card>
  );
}
