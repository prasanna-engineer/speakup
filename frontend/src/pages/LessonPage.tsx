// LessonPage.tsx — One grammar lesson: explanation, examples, common mistakes, then practice.

import { useState, type FormEvent } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";

import { grammarApi, type AnswerResult, type Exercise } from "../api";
import SpeakButton from "../components/SpeakButton";
import { Button, Card, ErrorText } from "../components/ui";

export default function LessonPage() {
  // useParams reads the :slug part of the URL, e.g. /grammar/past-simple → "past-simple"
  const { slug = "" } = useParams();
  const { data: lesson, isLoading, error } = useQuery({
    queryKey: ["lesson", slug],
    queryFn: () => grammarApi.lesson(slug),
  });

  if (isLoading) return <p className="text-slate-500">Loading lesson…</p>;
  if (error) return <ErrorText error={error} />;
  if (!lesson) return null;

  return (
    <div className="space-y-6">
      <Link to="/grammar" className="text-sm text-brand-600 hover:underline">← All lessons</Link>

      <div>
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium dark:bg-slate-800">{lesson.level}</span>
        <h1 className="mt-2 text-2xl font-semibold">{lesson.title}</h1>
        <p className="text-slate-500">{lesson.summary}</p>
      </div>

      <Card>
        {/* The explanation uses blank lines between paragraphs. We split on them. */}
        <div className="space-y-3 leading-relaxed">
          {lesson.explanation.split("\n\n").map((para, i) => (
            <p key={i} className="whitespace-pre-line">{para}</p>
          ))}
        </div>
      </Card>

      <Card>
        <h2 className="mb-3 font-semibold">Examples</h2>
        <ul className="space-y-1">
          {lesson.examples.map((ex) => (
            <li key={ex} className="flex items-center gap-1">
              <SpeakButton text={ex} />
              <span>{ex}</span>
            </li>
          ))}
        </ul>
      </Card>

      <Card>
        <h2 className="mb-3 font-semibold">Common mistakes</h2>
        <ul className="space-y-3">
          {lesson.common_mistakes.map((m) => (
            <li key={m.wrong}>
              <p><span className="text-red-600 line-through dark:text-red-400">{m.wrong}</span></p>
              <p className="font-medium text-green-700 dark:text-green-400">✓ {m.right}</p>
              <p className="text-sm text-slate-500">{m.why}</p>
            </li>
          ))}
        </ul>
      </Card>

      <h2 className="text-xl font-semibold">Practice</h2>
      <div className="space-y-4">
        {lesson.exercises.map((ex, i) => (
          <ExerciseCard key={ex.id} number={i + 1} exercise={ex} />
        ))}
      </div>
    </div>
  );
}

// One exercise. Each card keeps its own state, so you can answer them in any order.
function ExerciseCard({ number, exercise }: { number: number; exercise: Exercise }) {
  const queryClient = useQueryClient();
  const [typed, setTyped] = useState("");
  const [result, setResult] = useState<AnswerResult | null>(null);
  const [picked, setPicked] = useState<string | null>(null);

  const submit = useMutation({
    mutationFn: (answer: string) => grammarApi.answer(exercise.id, answer),
    onSuccess: (res) => {
      setResult(res);
      queryClient.invalidateQueries({ queryKey: ["lessons"] }); // Progress bars on the list page
    },
  });

  function tryAgain() {
    setResult(null);
    setPicked(null);
    setTyped("");
  }

  function handleFill(e: FormEvent) {
    e.preventDefault();
    if (typed.trim()) submit.mutate(typed);
  }

  return (
    <Card>
      <p className="text-sm text-slate-500">Question {number}</p>
      <p className="mt-1 text-lg">{exercise.prompt}</p>

      {exercise.kind === "choice" ? (
        <div className="mt-3 grid gap-2 sm:grid-cols-2">
          {exercise.options.map((opt) => {
            // After answering: green for the right answer, red for a wrong pick.
            let style = "border-slate-300 hover:border-brand-500 dark:border-slate-700";
            if (result) {
              if (opt === result.correct_answer) style = "border-green-600 bg-green-50 dark:bg-green-900/30";
              else if (opt === picked) style = "border-red-600 bg-red-50 dark:bg-red-900/30";
              else style = "border-slate-200 opacity-60 dark:border-slate-800";
            }
            return (
              <button
                key={opt}
                disabled={!!result || submit.isPending}
                onClick={() => {
                  setPicked(opt);
                  submit.mutate(opt);
                }}
                className={`rounded-lg border bg-white p-3 text-left text-sm dark:bg-slate-900 ${style}`}
              >
                {opt}
              </button>
            );
          })}
        </div>
      ) : (
        <form onSubmit={handleFill} className="mt-3 flex gap-2">
          <input
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            disabled={!!result}
            placeholder="Type your answer"
            aria-label={`Answer for question ${number}`}
            className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-500 dark:border-slate-700 dark:bg-slate-950"
          />
          {!result && <Button type="submit" disabled={submit.isPending || !typed.trim()}>Check</Button>}
        </form>
      )}

      <ErrorText error={submit.error} />

      {result && (
        <div className={`mt-3 rounded-lg p-3 text-sm ${result.correct ? "bg-green-50 dark:bg-green-900/30" : "bg-red-50 dark:bg-red-900/30"}`}>
          <p className="font-semibold">
            {result.correct ? "✓ Correct!" : `✗ Not quite. Answer: ${result.correct_answer}`}
          </p>
          <p className="mt-1">{result.explanation}</p>
          {!result.correct && (
            <button onClick={tryAgain} className="mt-2 font-medium text-brand-600 hover:underline">Try again</button>
          )}
        </div>
      )}
    </Card>
  );
}
