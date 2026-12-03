// ListeningPage.tsx — Dictation (listen and type) plus listening comprehension texts.

import { useState, type FormEvent } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";

import { practiceApi, type WordResult } from "../api";
import { speak } from "../components/SpeakButton";
import TextList from "../components/TextList";
import { Button, Card, ErrorText } from "../components/ui";

const WORD_STYLE: Record<WordResult["status"], string> = {
  correct: "text-green-700 dark:text-green-400",
  wrong: "text-red-600 underline decoration-wavy dark:text-red-400",
  missed: "text-slate-400 line-through",
};

function Dictation() {
  const ids = useQuery({ queryKey: ["dictation"], queryFn: practiceApi.dictationIds });
  const [index, setIndex] = useState(0);
  const [typed, setTyped] = useState("");

  const id = ids.data?.[index % (ids.data.length || 1)];
  // The sentence to play. The page never SHOWS it until you've answered.
  const audio = useQuery({
    queryKey: ["dictation-audio", id],
    queryFn: () => practiceApi.dictationAudio(id!),
    enabled: id !== undefined,
  });
  const check = useMutation({ mutationFn: (text: string) => practiceApi.dictation(id!, text) });

  function play(rate = 0.9) {
    if (!audio.data) return;
    // Use the browser voice, a bit slower for "Slow".
    const u = new SpeechSynthesisUtterance(audio.data.text);
    u.lang = "en-US";
    u.rate = rate;
    speechSynthesis.cancel();
    speechSynthesis.speak(u);
  }

  function next() {
    setIndex(index + 1);
    setTyped("");
    check.reset();
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (typed.trim()) check.mutate(typed.trim());
  }

  if (!ids.data?.length) return <ErrorText error={ids.error} />;
  const result = check.data;

  return (
    <Card className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-lg font-semibold">Dictation</h2>
          <p className="text-sm text-slate-500">Listen, then type exactly what you hear.</p>
        </div>
        <span className="text-xs text-slate-400">Sentence {(index % ids.data.length) + 1} of {ids.data.length} · {audio.data?.level}</span>
      </div>

      <div className="flex gap-2">
        <Button onClick={() => play()} disabled={!audio.data}>▶ Play</Button>
        <Button variant="secondary" onClick={() => play(0.6)} disabled={!audio.data}>🐢 Slow</Button>
      </div>

      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          value={typed}
          onChange={(e) => setTyped(e.target.value)}
          disabled={!!result}
          placeholder="Type what you hear…"
          aria-label="What you heard"
          className="min-w-0 flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-500 dark:border-slate-700 dark:bg-slate-950"
        />
        {!result && <Button type="submit" disabled={!typed.trim() || check.isPending}>Check</Button>}
      </form>
      <ErrorText error={check.error ?? audio.error} />

      {result && (
        <div className="space-y-2 rounded-lg bg-slate-50 p-4 dark:bg-slate-800/50">
          <p className="font-serif text-3xl font-semibold text-brand-600">{result.score}%</p>
          <p className="leading-relaxed">
            {result.words.map((w, i) => (
              <span key={i} className={WORD_STYLE[w.status]} title={w.heard ? `You typed: "${w.heard}"` : undefined}>{w.word} </span>
            ))}
          </p>
          {result.xp > 0 && <p className="text-sm text-green-700 dark:text-green-400">+{result.xp} XP</p>}
          <div className="flex gap-2">
            <Button variant="secondary" onClick={() => speak(result.sentence)}>🔊 Hear it again</Button>
            <Button onClick={next}>Next sentence →</Button>
          </div>
        </div>
      )}
    </Card>
  );
}

export default function ListeningPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Listening</h1>
        <p className="text-slate-500">Train your ears: type what you hear, or listen to short texts and answer questions.</p>
      </div>
      <Dictation />
      <div>
        <h2 className="text-xl font-semibold">Listen and answer</h2>
        <p className="text-sm text-slate-500">You'll hear a short text, then answer 3 questions. The text appears after you answer.</p>
      </div>
      <TextList kind="listening" />
    </div>
  );
}
