// ReadAloudPage.tsx — Read a sentence out loud, see which words were understood.

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { speakingApi, type WordResult } from "../api";
import SpeakButton from "../components/SpeakButton";
import SpeakOrType from "../components/SpeakOrType";
import { Button, Card, ErrorText } from "../components/ui";

// One colour per word status
const WORD_STYLE: Record<WordResult["status"], string> = {
  correct: "text-green-700 dark:text-green-400",
  wrong: "text-red-600 underline decoration-wavy dark:text-red-400",
  missed: "text-slate-400 line-through",
};

export default function ReadAloudPage() {
  const queryClient = useQueryClient();
  const { data: sentences, isLoading, error } = useQuery({ queryKey: ["sentences"], queryFn: speakingApi.sentences });
  const [index, setIndex] = useState(0);

  const attempt = useMutation({
    mutationFn: ({ id, transcript }: { id: number; transcript: string }) => speakingApi.attempt(id, transcript),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["sentences"] }), // Refresh best scores
  });

  if (isLoading) return <p className="text-slate-500">Loading sentences…</p>;
  if (error) return <ErrorText error={error} />;
  if (!sentences?.length) return <p className="text-slate-500">No sentences yet. Run the seed script.</p>;

  const sentence = sentences[index % sentences.length]; // % wraps around to the start
  const result = attempt.data;

  function goTo(i: number) {
    setIndex((i + sentences!.length) % sentences!.length);
    attempt.reset(); // Clear the previous result
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <Link to="/speaking" className="text-sm text-brand-600 hover:underline">← Speaking</Link>

      <div className="flex items-center justify-between text-sm text-slate-500">
        <span>Sentence {(index % sentences.length) + 1} of {sentences.length} · {sentence.level}</span>
        {sentence.best_score !== null && <span>Your best: {sentence.best_score}%</span>}
      </div>

      <Card className="space-y-4 text-center">
        <div className="flex items-center justify-center gap-1">
          <p className="font-serif text-2xl">{sentence.text}</p>
          <SpeakButton text={sentence.text} />
        </div>
        <p className="text-sm text-slate-500">💡 {sentence.focus}</p>
      </Card>

      <div>
        <p className="mb-2 text-sm text-slate-500">
          Listen first if you like, then press 🎤 and read the sentence out loud.
        </p>
        <SpeakOrType
          autoSubmitSpeech
          disabled={attempt.isPending}
          placeholder="No microphone? Type what you'd say"
          submitLabel="Check"
          onSubmit={(transcript) => attempt.mutate({ id: sentence.id, transcript })}
        />
      </div>

      <ErrorText error={attempt.error} />

      {result && (
        <Card className="space-y-3 text-center">
          <p className="font-serif text-5xl font-semibold text-brand-600">{result.score}%</p>
          <p className="text-lg leading-relaxed">
            {result.words.map((w, i) => (
              // title shows what was heard when you hover over a red word
              <span key={i} className={WORD_STYLE[w.status]} title={w.heard ? `Heard: "${w.heard}"` : undefined}>
                {w.word}{" "}
              </span>
            ))}
          </p>
          {result.words.some((w) => w.status === "wrong") && (
            <ul className="text-sm text-slate-500">
              {result.words.filter((w) => w.status === "wrong").map((w, i) => (
                <li key={i}>“{w.word}” sounded like “{w.heard}”</li>
              ))}
            </ul>
          )}
          <p className="text-xs text-slate-400">
            <span className="text-green-700 dark:text-green-400">green</span> = understood ·{" "}
            <span className="text-red-600 dark:text-red-400">red</span> = heard as something else ·{" "}
            <span className="line-through">grey</span> = not heard
          </p>
        </Card>
      )}

      <div className="flex justify-between">
        <Button variant="secondary" onClick={() => goTo(index - 1)}>← Previous</Button>
        <Button variant="secondary" onClick={() => goTo(index + 1)}>Next →</Button>
      </div>
    </div>
  );
}
