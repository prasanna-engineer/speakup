// QuizPage.tsx — Multiple-choice: pick the right meaning for each word.

import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";

import { api } from "../api";
import SpeakButton from "../components/SpeakButton";
import { Button, Card, ErrorText } from "../components/ui";

export default function QuizPage() {
  // refetch() gives us a brand-new random quiz when we click "Play again".
  const { data: questions, isLoading, error, refetch } = useQuery({
    queryKey: ["quiz"],
    queryFn: () => api.quiz(),
    staleTime: Infinity,
  });

  const [index, setIndex] = useState(0);
  const [picked, setPicked] = useState<number | null>(null); // Which option the user clicked
  const [score, setScore] = useState(0);
  // At the end, report the score to earn XP.
  const report = useMutation({ mutationFn: ({ correct, total }: { correct: number; total: number }) => api.quizResult(correct, total) });

  function restart() {
    setIndex(0);
    setPicked(null);
    setScore(0);
    report.reset();
    refetch();
  }

  if (isLoading) return <p className="text-slate-500">Making your quiz…</p>;
  if (error) return <ErrorText error={error} />;
  if (!questions) return null;

  // All questions answered → show the score
  if (index >= questions.length) {
    return (
      <Card className="mx-auto max-w-md text-center">
        <h1 className="text-xl font-semibold">Your score</h1>
        <p className="mt-2 font-serif text-5xl font-semibold text-brand-600">{score}/{questions.length}</p>
        {report.data && report.data.xp > 0 && <p className="mt-2 text-sm text-green-700 dark:text-green-400">+{report.data.xp} XP</p>}
        <Button className="mt-6" onClick={restart}>Play again</Button>
      </Card>
    );
  }

  const q = questions[index];
  const answered = picked !== null;

  function choose(i: number) {
    if (answered) return; // Only one try per question
    setPicked(i);
    if (i === q.answer_index) setScore((s) => s + 1);
  }

  // Colour each option after answering: green = correct, red = your wrong pick.
  function optionStyle(i: number) {
    if (!answered) return "border-slate-300 hover:border-brand-500 dark:border-slate-700";
    if (i === q.answer_index) return "border-green-600 bg-green-50 dark:bg-green-900/30";
    if (i === picked) return "border-red-600 bg-red-50 dark:bg-red-900/30";
    return "border-slate-200 opacity-60 dark:border-slate-800";
  }

  return (
    <div className="mx-auto max-w-md space-y-4">
      <div className="flex justify-between text-sm text-slate-500">
        <span>Question {index + 1} of {questions.length}</span>
        <span>Score: {score}</span>
      </div>

      <Card className="text-center">
        <p className="text-sm text-slate-500">What does this word mean?</p>
        <div className="mt-2 flex items-center justify-center gap-1">
          <h1 className="text-3xl font-semibold">{q.word}</h1>
          <SpeakButton text={q.word} />
        </div>
      </Card>

      <div className="space-y-2">
        {q.options.map((opt, i) => (
          <button
            key={i}
            onClick={() => choose(i)}
            disabled={answered}
            className={`w-full rounded-lg border bg-white p-3 text-left text-sm dark:bg-slate-900 ${optionStyle(i)}`}
          >
            {opt}
          </button>
        ))}
      </div>

      {answered && (
        <Button
          className="w-full"
          onClick={() => {
            if (index + 1 === questions.length) report.mutate({ correct: score, total: questions.length }); // Last question
            setIndex(index + 1);
            setPicked(null);
          }}
        >
          {index + 1 < questions.length ? "Next question" : "See my score"}
        </Button>
      )}
    </div>
  );
}
