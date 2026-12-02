// CheckerPage.tsx — Write a sentence; the AI corrects it and explains each mistake.

import { useState, type FormEvent } from "react";
import { useMutation } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { grammarApi } from "../api";
import SpeakButton from "../components/SpeakButton";
import { Button, Card, ErrorText } from "../components/ui";

const EXAMPLES = ["She don't like coffee.", "I have went to London last year.", "He is very good in English."];

export default function CheckerPage() {
  const [sentence, setSentence] = useState("");
  // The mutation keeps the last result in `check.data`.
  const check = useMutation({ mutationFn: grammarApi.check });

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (sentence.trim().length >= 2) check.mutate(sentence.trim());
  }

  const result = check.data;

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <Link to="/grammar" className="text-sm text-brand-600 hover:underline">← Grammar</Link>
      <div>
        <h1 className="text-2xl font-semibold">Check my sentence</h1>
        <p className="text-slate-500">Write a sentence in English. The AI will fix it and explain why.</p>
      </div>

      <Card>
        <form onSubmit={handleSubmit} className="space-y-3">
          <textarea
            value={sentence}
            onChange={(e) => setSentence(e.target.value)}
            maxLength={500}
            rows={3}
            placeholder="e.g. Yesterday I go to the market with my friend."
            aria-label="Your sentence"
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100 dark:border-slate-700 dark:bg-slate-950"
          />
          <div className="flex flex-wrap items-center gap-2">
            <Button type="submit" disabled={check.isPending || sentence.trim().length < 2}>
              {check.isPending ? "Checking…" : "Check"}
            </Button>
            <span className="text-xs text-slate-400">Try:</span>
            {EXAMPLES.map((ex) => (
              <button
                key={ex}
                type="button"
                onClick={() => setSentence(ex)}
                className="rounded-full border border-slate-300 px-3 py-1 text-xs hover:border-brand-500 dark:border-slate-700"
              >
                {ex}
              </button>
            ))}
          </div>
        </form>
      </Card>

      <ErrorText error={check.error} />

      {result && (
        <Card className="space-y-4">
          {result.is_correct ? (
            <p className="text-lg font-semibold text-green-700 dark:text-green-400">✓ Perfect! Your sentence is correct.</p>
          ) : (
            <div>
              <p className="text-sm text-slate-500">Corrected sentence</p>
              <div className="flex items-center gap-1">
                <p className="text-lg font-semibold text-green-700 dark:text-green-400">{result.corrected_sentence}</p>
                <SpeakButton text={result.corrected_sentence} />
              </div>
            </div>
          )}

          {result.mistakes.length > 0 && (
            <ul className="space-y-3">
              {result.mistakes.map((m, i) => (
                <li key={i} className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/50">
                  <p>
                    <span className="text-red-600 line-through dark:text-red-400">{m.original}</span>
                    {" → "}
                    <span className="font-medium text-green-700 dark:text-green-400">{m.correction}</span>
                  </p>
                  <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{m.explanation}</p>
                </li>
              ))}
            </ul>
          )}

          <p className="rounded-lg bg-brand-50 p-3 text-sm text-brand-700 dark:bg-brand-700/20 dark:text-brand-100">
            💡 {result.tip}
          </p>
        </Card>
      )}
    </div>
  );
}
