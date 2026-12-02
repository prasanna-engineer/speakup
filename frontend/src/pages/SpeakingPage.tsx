// SpeakingPage.tsx — Choose read-aloud practice or a conversation scenario.

import { useMutation, useQuery } from "@tanstack/react-query";
import { Link, useNavigate } from "react-router-dom";

import { speakingApi } from "../api";
import { Card, ErrorText } from "../components/ui";

export default function SpeakingPage() {
  const navigate = useNavigate();
  const scenarios = useQuery({ queryKey: ["scenarios"], queryFn: speakingApi.scenarios });

  // Starting a conversation creates it on the server, then opens its page.
  const start = useMutation({
    mutationFn: speakingApi.start,
    onSuccess: (conv) => navigate(`/speaking/chat/${conv.id}`),
  });

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold">Speaking</h1>

      <Link to="/speaking/read" className="block rounded-2xl bg-brand-600 p-6 text-white shadow-sm hover:bg-brand-700">
        <p className="text-lg font-semibold">🎤 Read aloud →</p>
        <p className="text-sm text-brand-100">Read sentences out loud and see which words were understood.</p>
      </Link>

      <div>
        <h2 className="text-xl font-semibold">Conversation practice</h2>
        <p className="text-slate-500">Role-play a real situation with an AI partner. You'll get feedback at the end.</p>
      </div>

      <ErrorText error={scenarios.error ?? start.error} />

      <div className="grid gap-4 sm:grid-cols-2">
        {scenarios.data?.map((s) => (
          <button
            key={s.slug}
            onClick={() => start.mutate(s.slug)}
            disabled={start.isPending}
            className="text-left disabled:opacity-60"
          >
            <Card className="h-full transition hover:border-brand-500">
              <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium dark:bg-slate-800">{s.level}</span>
              <h3 className="mt-2 text-lg font-semibold">{s.title}</h3>
              <p className="text-sm text-slate-500">{s.description}</p>
              <p className="mt-3 text-xs text-slate-400">
                <span className="font-medium">Your goal:</span> {s.goal}
              </p>
              {start.isPending && start.variables === s.slug && <p className="mt-2 text-sm text-brand-600">Starting…</p>}
            </Card>
          </button>
        ))}
      </div>
    </div>
  );
}
