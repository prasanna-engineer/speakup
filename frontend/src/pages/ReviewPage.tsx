// ReviewPage.tsx — Flashcards with spaced repetition.
// 1. See the word.  2. Try to remember the meaning.  3. Flip.  4. Say how well you knew it.

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { api } from "../api";
import SpeakButton from "../components/SpeakButton";
import { Button, Card, ErrorText } from "../components/ui";

// The four answer buttons and the "quality" number (0–5) each sends to the backend.
const GRADES = [
  { label: "Again", quality: 1, hint: "I forgot", style: "bg-red-600 hover:bg-red-700" },
  { label: "Hard", quality: 3, hint: "Took a while", style: "bg-amber-600 hover:bg-amber-700" },
  { label: "Good", quality: 4, hint: "I knew it", style: "bg-green-600 hover:bg-green-700" },
  { label: "Easy", quality: 5, hint: "Too easy", style: "bg-brand-600 hover:bg-brand-700" },
];

export default function ReviewPage() {
  const queryClient = useQueryClient();
  // staleTime: Infinity → load the cards once per visit; don't reshuffle while you're reviewing.
  const { data: cards, isLoading, error } = useQuery({ queryKey: ["due"], queryFn: api.dueCards, staleTime: Infinity });

  const [index, setIndex] = useState(0);         // Which card we're on
  const [flipped, setFlipped] = useState(false); // Is the answer showing?
  const [reviewed, setReviewed] = useState(0);

  const grade = useMutation({
    mutationFn: ({ wordId, quality }: { wordId: number; quality: number }) => api.submitReview(wordId, quality),
    onSuccess: () => {
      setReviewed((n) => n + 1);
      setIndex((i) => i + 1); // Next card
      setFlipped(false);
      queryClient.invalidateQueries({ queryKey: ["stats"] });
    },
  });

  if (isLoading) return <p className="text-slate-500">Loading cards…</p>;
  if (error) return <ErrorText error={error} />;

  const card = cards?.[index];

  // Finished, or nothing due
  if (!card) {
    return (
      <Card className="mx-auto max-w-md text-center">
        <p className="text-4xl">🎉</p>
        <h1 className="mt-2 text-xl font-semibold">{reviewed > 0 ? `Done! You reviewed ${reviewed} words.` : "Nothing to review right now"}</h1>
        <p className="mt-2 text-slate-500">Come back tomorrow, or add new words to your deck.</p>
        <div className="mt-4 flex justify-center gap-2">
          <Link to="/vocabulary"><Button>Learn new words</Button></Link>
          <Button
            variant="secondary"
            onClick={() => {
              setIndex(0);
              setReviewed(0);
              queryClient.invalidateQueries({ queryKey: ["due"] }); // Check again
            }}
          >
            Check again
          </Button>
        </div>
      </Card>
    );
  }

  return (
    <div className="mx-auto max-w-md space-y-4">
      <p className="text-center text-sm text-slate-500">Card {index + 1} of {cards!.length}</p>

      <Card className="min-h-64 text-center">
        <div className="flex items-center justify-center gap-1">
          <h1 className="text-3xl font-semibold">{card.word.word}</h1>
          <SpeakButton text={card.word.word} />
        </div>
        <p className="text-slate-500">{card.word.ipa} · <i>{card.word.part_of_speech}</i></p>

        {flipped ? (
          <div className="mt-6 space-y-2">
            <p className="text-lg">{card.word.meaning}</p>
            <p className="text-sm italic text-slate-500">“{card.word.example}”</p>
          </div>
        ) : (
          <p className="mt-10 text-slate-400">Do you remember what it means?</p>
        )}
      </Card>

      {flipped ? (
        <div className="grid grid-cols-4 gap-2">
          {GRADES.map((g) => (
            <button
              key={g.label}
              disabled={grade.isPending}
              onClick={() => grade.mutate({ wordId: card.word.id, quality: g.quality })}
              className={`rounded-lg px-2 py-3 text-white disabled:opacity-50 ${g.style}`}
            >
              <span className="block text-sm font-semibold">{g.label}</span>
              <span className="block text-xs opacity-80">{g.hint}</span>
            </button>
          ))}
        </div>
      ) : (
        <Button className="w-full py-3" onClick={() => setFlipped(true)}>Show answer</Button>
      )}
      <ErrorText error={grade.error} />
    </div>
  );
}
