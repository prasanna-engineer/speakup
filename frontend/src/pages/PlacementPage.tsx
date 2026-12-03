// PlacementPage.tsx — 12 quick questions to find your starting level. You can skip it.

import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";

import { api, placementApi } from "../api";
import { useAuth } from "../auth";
import { Button, Card, ErrorText } from "../components/ui";

const LEVEL_NAMES: Record<string, string> = {
  A1: "Beginner", A2: "Elementary", B1: "Intermediate", B2: "Upper intermediate", C1: "Advanced",
};

export default function PlacementPage() {
  const { user, setUser } = useAuth();
  const navigate = useNavigate();
  const { data: questions, isLoading, error } = useQuery({ queryKey: ["placement"], queryFn: placementApi.questions, staleTime: Infinity });

  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState<number[]>([]);

  const submit = useMutation({
    mutationFn: placementApi.submit,
    // After the test, reload "me" so the new level shows everywhere.
    onSuccess: async () => setUser(await api.me()),
  });
  const skip = useMutation({
    mutationFn: placementApi.skip,
    onSuccess: (u) => {
      setUser(u);
      navigate("/");
    },
  });

  if (isLoading) return <p className="text-slate-500">Loading…</p>;
  if (error) return <ErrorText error={error} />;
  if (!questions) return null;

  // Finished: show the result
  if (submit.data) {
    const r = submit.data;
    return (
      <Card className="mx-auto max-w-md space-y-3 text-center">
        <p className="text-4xl">🎯</p>
        <h1 className="text-2xl font-semibold">Your level: {r.level}</h1>
        <p className="text-slate-500">{LEVEL_NAMES[r.level]} · {r.correct} of {r.total} correct</p>
        <p className="text-sm text-slate-500">
          The app will now suggest lessons and practice at this level. You can change it any time on your profile.
        </p>
        <Button onClick={() => navigate("/")}>Start learning →</Button>
      </Card>
    );
  }

  const q = questions[index];

  function choose(option: number) {
    const next = [...answers, option]; // [...a, x] = a copy of a with x added at the end
    setAnswers(next);
    if (next.length === questions!.length) submit.mutate(next);
    else setIndex(index + 1);
  }

  return (
    <div className="mx-auto max-w-md space-y-4">
      <div className="text-center">
        <h1 className="text-2xl font-semibold">{user?.placement_done ? "Placement test" : `Welcome, ${user?.display_name}!`}</h1>
        <p className="text-slate-500">Answer 12 quick questions so we can find the right level for you.</p>
      </div>

      <div className="h-2 rounded-full bg-slate-100 dark:bg-slate-800">
        <div className="h-2 rounded-full bg-brand-600 transition-all" style={{ width: `${(index / questions.length) * 100}%` }} />
      </div>
      <p className="text-center text-sm text-slate-500">Question {index + 1} of {questions.length}</p>

      <Card className="text-center">
        <p className="font-serif text-xl">{q.question}</p>
      </Card>

      <div className="space-y-2">
        {q.options.map((opt, i) => (
          <button
            key={opt}
            disabled={submit.isPending}
            onClick={() => choose(i)}
            className="w-full rounded-lg border border-slate-300 bg-white p-3 text-left text-sm hover:border-brand-500 dark:border-slate-700 dark:bg-slate-900"
          >
            {opt}
          </button>
        ))}
        <button
          disabled={submit.isPending}
          onClick={() => choose(-1)}
          className="w-full p-2 text-sm text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
        >
          I don't know
        </button>
      </div>

      <ErrorText error={submit.error ?? skip.error} />
      {submit.isPending && <p className="text-center text-slate-500">Working out your level…</p>}

      {!user?.placement_done && (
        <p className="text-center text-sm">
          <button onClick={() => skip.mutate()} className="text-slate-500 underline hover:text-slate-800 dark:hover:text-slate-200">
            Skip for now (start at A1)
          </button>
        </p>
      )}
    </div>
  );
}
