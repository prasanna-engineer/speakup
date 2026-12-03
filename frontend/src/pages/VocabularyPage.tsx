// VocabularyPage.tsx — Pick a topic, read the words, add them to your review deck.

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { api } from "../api";
import SpeakButton from "../components/SpeakButton";
import { Button, Card, ErrorText } from "../components/ui";

// "daily-life" → "Daily life"
const prettyTopic = (t: string) => t.charAt(0).toUpperCase() + t.slice(1).replace("-", " ");

export default function VocabularyPage() {
  const [topic, setTopic] = useState<string | null>(null); // null = no topic chosen yet
  const queryClient = useQueryClient();

  const topics = useQuery({ queryKey: ["topics"], queryFn: api.topics });

  // The query key includes the topic, so each topic is cached separately.
  // enabled: only run once a topic is chosen.
  const words = useQuery({
    queryKey: ["words", topic],
    queryFn: () => api.words(topic!),
    enabled: topic !== null,
  });

  // useMutation is for actions that CHANGE data (POST/PUT/DELETE).
  const learn = useMutation({
    mutationFn: api.learnWord,
    onSuccess: () => {
      // The word list, topic counts and stats are now out of date → refetch them.
      queryClient.invalidateQueries({ queryKey: ["words"] });
      queryClient.invalidateQueries({ queryKey: ["topics"] });
      queryClient.invalidateQueries({ queryKey: ["stats"] });
      queryClient.invalidateQueries({ queryKey: ["due"] });
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">Vocabulary</h1>
        <div className="flex gap-2">
          <Link to="/review"><Button>Review due words</Button></Link>
          <Link to="/quiz"><Button variant="secondary">Take a quiz</Button></Link>
        </div>
      </div>
      <ErrorText error={topics.error ?? words.error ?? learn.error} />

      {/* Topic buttons */}
      <div className="flex flex-wrap gap-2">
        {topics.data?.map((t) => (
          <button
            key={t.topic}
            onClick={() => setTopic(t.topic)}
            className={`rounded-full border px-4 py-2 text-sm ${
              topic === t.topic
                ? "border-brand-600 bg-brand-600 text-white"
                : "border-slate-300 bg-white hover:border-brand-500 dark:border-slate-700 dark:bg-slate-900"
            }`}
          >
            {prettyTopic(t.topic)} <span className="opacity-70">{t.learning}/{t.total}</span>
          </button>
        ))}
      </div>

      {topic === null && <p className="text-slate-500">Choose a topic to see its words.</p>}
      {words.isLoading && <p className="text-slate-500">Loading words…</p>}

      {/* Word cards */}
      <div className="grid gap-4 sm:grid-cols-2">
        {words.data?.map((w) => (
          <Card key={w.id}>
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="flex items-center gap-1">
                  <h2 className="text-xl font-semibold">{w.word}</h2>
                  <SpeakButton text={w.word} />
                </div>
                <p className="text-sm text-slate-500">
                  {w.ipa} · <i>{w.part_of_speech}</i> · {w.level}
                </p>
              </div>
              {w.is_learning ? (
                <span className="rounded-full bg-green-100 px-3 py-1 text-xs font-medium text-green-700 dark:bg-green-900/40 dark:text-green-300">
                  ✓ Learning
                </span>
              ) : (
                <Button
                  variant="secondary"
                  disabled={learn.isPending && learn.variables === w.id}
                  onClick={() => learn.mutate(w.id)}
                >
                  + Learn
                </Button>
              )}
            </div>
            <p className="mt-3">{w.meaning}</p>
            <p className="mt-2 text-sm italic text-slate-500">“{w.example}”</p>
          </Card>
        ))}
      </div>
    </div>
  );
}
