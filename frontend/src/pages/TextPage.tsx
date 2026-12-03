// TextPage.tsx — One listening or reading text with its questions.
//   kind="listening": play the text with the browser voice; show it only after answering
//   kind="reading":   show the text; words in our dictionary can be tapped for their meaning

import { Fragment, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";

import { api, practiceApi, type DictionaryWord, type TextKind } from "../api";
import { speak } from "../components/SpeakButton";
import { Button, Card, ErrorText } from "../components/ui";

export default function TextPage({ kind }: { kind: TextKind }) {
  const { slug = "" } = useParams();
  const queryClient = useQueryClient();
  const { data: text, isLoading, error } = useQuery({ queryKey: ["text", slug], queryFn: () => practiceApi.text(slug) });

  const [answers, setAnswers] = useState<(number | null)[]>([]);
  const [selectedWord, setSelectedWord] = useState<DictionaryWord | null>(null);

  const check = useMutation({
    mutationFn: (a: number[]) => practiceApi.answer(slug, a),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["texts", kind] }), // Update "Best: x/y"
  });
  const learn = useMutation({
    mutationFn: api.learnWord,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["text", slug] }); // Refresh "in deck" status
      queryClient.invalidateQueries({ queryKey: ["stats"] });
    },
  });

  if (isLoading) return <p className="text-slate-500">Loading…</p>;
  if (error) return <ErrorText error={error} />;
  if (!text) return null;

  const result = check.data;
  const allAnswered = text.questions.every((_, i) => answers[i] !== undefined && answers[i] !== null);
  const showText = kind === "reading" || !!result;

  // Look up dictionary words fast: { "luggage": {...}, ... }
  const dictionary = new Map(text.dictionary_words.map((w) => [w.word.toLowerCase(), w]));
  // Keep the newest "in deck" status for the open word popup.
  const openWord = selectedWord ? dictionary.get(selectedWord.word.toLowerCase()) ?? selectedWord : null;

  function choose(q: number, option: number) {
    const next = [...answers];
    next[q] = option;
    setAnswers(next);
  }

  // Split a paragraph into words and spaces, and turn dictionary words into buttons.
  function renderParagraph(paragraph: string) {
    return paragraph.split(/(\s+)/).map((token, i) => {
      const clean = token.toLowerCase().replace(/[^a-z0-9'’]/g, "");
      const entry = dictionary.get(clean);
      if (!entry) return <Fragment key={i}>{token}</Fragment>;
      // Keep punctuation like "luggage," outside the highlight.
      const match = token.match(/^([^A-Za-z0-9]*)(.*?)([^A-Za-z0-9]*)$/)!;
      return (
        <Fragment key={i}>
          {match[1]}
          <button
            onClick={() => setSelectedWord(entry)}
            className="border-b-2 border-dotted border-brand-500 hover:bg-brand-50 dark:hover:bg-brand-700/20"
          >
            {match[2]}
          </button>
          {match[3]}
        </Fragment>
      );
    });
  }

  return (
    // While the word popup is open, extra space at the bottom (pb-40) lets you scroll
    // everything above it, so the popup never hides the last button.
    <div className={`mx-auto max-w-2xl space-y-5 ${openWord ? "pb-40" : ""}`}>
      <Link to={`/${kind}`} className="text-sm text-brand-600 hover:underline">← {kind === "listening" ? "Listening" : "Reading"}</Link>
      <div>
        <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium dark:bg-slate-800">{text.level}</span>
        <h1 className="mt-2 text-2xl font-semibold">{text.title}</h1>
      </div>

      {kind === "listening" && (
        <Card className="flex flex-wrap items-center gap-3">
          <Button onClick={() => speak(text.body)}>▶ Play</Button>
          <Button variant="secondary" onClick={() => speechSynthesis.cancel()}>■ Stop</Button>
          <p className="text-sm text-slate-500">Listen as many times as you like, then answer the questions.</p>
        </Card>
      )}

      {showText && (
        <Card className="space-y-3 font-serif text-lg leading-relaxed">
          {kind === "listening" && <p className="font-sans text-xs uppercase tracking-wide text-slate-400">Transcript</p>}
          {text.body.split("\n\n").map((p, i) => <p key={i}>{renderParagraph(p)}</p>)}
        </Card>
      )}

      {/* The word popup, pinned to the bottom of the screen ("fixed") so it's always visible */}
      {openWord && (
        <Card className="fixed bottom-4 left-1/2 z-20 flex w-[calc(100%-2rem)] max-w-xl -translate-x-1/2 items-start justify-between gap-3 border-brand-500/50 shadow-lg">
          <div>
            <p className="font-serif text-xl font-semibold">{openWord.word}</p>
            <p className="text-sm">{openWord.meaning}</p>
          </div>
          <div className="flex shrink-0 items-center gap-2">
            <button onClick={() => speak(openWord.word)} aria-label={`Listen to ${openWord.word}`} className="p-1">🔊</button>
            {openWord.in_deck ? (
              <span className="text-xs text-green-700 dark:text-green-400">✓ In your deck</span>
            ) : (
              <Button variant="secondary" disabled={learn.isPending} onClick={() => learn.mutate(openWord.id)}>+ Save</Button>
            )}
            <button onClick={() => setSelectedWord(null)} aria-label="Close" className="p-1 text-slate-400">✕</button>
          </div>
        </Card>
      )}

      <h2 className="text-xl font-semibold">Questions</h2>
      <div className="space-y-4">
        {text.questions.map((q, qi) => (
          <Card key={qi}>
            <p className="font-medium">{qi + 1}. {q.question}</p>
            <div className="mt-3 grid gap-2 sm:grid-cols-2">
              {q.options.map((opt, oi) => {
                let style = answers[qi] === oi ? "border-brand-600 bg-brand-50 dark:bg-brand-700/20" : "border-slate-300 hover:border-brand-500 dark:border-slate-700";
                if (result) {
                  if (oi === result.correct_answers[qi]) style = "border-green-600 bg-green-50 dark:bg-green-900/30";
                  else if (oi === answers[qi]) style = "border-red-600 bg-red-50 dark:bg-red-900/30";
                  else style = "border-slate-200 opacity-60 dark:border-slate-800";
                }
                return (
                  <button
                    key={oi}
                    disabled={!!result}
                    onClick={() => choose(qi, oi)}
                    className={`rounded-lg border bg-white p-3 text-left text-sm dark:bg-slate-900 ${style}`}
                  >
                    {opt}
                  </button>
                );
              })}
            </div>
          </Card>
        ))}
      </div>

      <ErrorText error={check.error ?? learn.error} />

      {result ? (
        <Card className="text-center">
          <p className="font-serif text-4xl font-semibold text-brand-600">{result.correct}/{result.total}</p>
          {result.xp > 0 && <p className="text-sm text-green-700 dark:text-green-400">+{result.xp} XP</p>}
          <div className="mt-3 flex justify-center gap-2">
            <Button variant="secondary" onClick={() => { setAnswers([]); check.reset(); }}>Try again</Button>
            <Link to={`/${kind}`}><Button>More {kind} →</Button></Link>
          </div>
        </Card>
      ) : (
        <Button className="w-full" disabled={!allAnswered || check.isPending} onClick={() => check.mutate(answers as number[])}>
          {allAnswered ? "Check my answers" : "Answer every question to check"}
        </Button>
      )}
    </div>
  );
}
