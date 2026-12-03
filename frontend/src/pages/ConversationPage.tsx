// ConversationPage.tsx — Chat with the AI partner in a role-play, then get feedback.

import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";

import { speakingApi, type Conversation, type ConversationFeedback } from "../api";
import SpeakButton, { speak } from "../components/SpeakButton";
import { loadVoiceChat, saveVoiceChat } from "../voiceSetting";
import SpeakOrType from "../components/SpeakOrType";
import { Button, Card, ErrorText } from "../components/ui";

const AUTO_SPEAK_KEY = "speakup_auto_speak";

// localStorage can fail (private windows, blocked storage), so always use try/catch.
function loadAutoSpeak(): boolean {
  try {
    return localStorage.getItem(AUTO_SPEAK_KEY) !== "off";
  } catch {
    return true;
  }
}

export default function ConversationPage() {
  const id = Number(useParams().id);
  const queryClient = useQueryClient();
  const [autoSpeak, setAutoSpeak] = useState(loadAutoSpeak);
  // Voice chat: you speak and it sends; the reply is read aloud, then the mic opens again.
  const [voice, setVoice] = useState(loadVoiceChat);
  const [listenSignal, setListenSignal] = useState(0);
  function toggleVoice() {
    const next = !voice;
    setVoice(next);
    saveVoiceChat(next);
  }
  const bottomRef = useRef<HTMLDivElement>(null);

  const { data: conv, isLoading, error } = useQuery({
    queryKey: ["conversation", id],
    queryFn: () => speakingApi.conversation(id),
  });

  // Both actions return the updated conversation, so we put it straight into the cache.
  const updateCache = (c: Conversation) => queryClient.setQueryData(["conversation", id], c);

  const send = useMutation({
    mutationFn: (text: string) => speakingApi.send(id, text),
    onSuccess: (c) => {
      updateCache(c);
      const reply = c.messages[c.messages.length - 1].content;
      if (voice) speak(reply, () => setListenSignal((n) => n + 1)); // Voice chat: read it, then listen again
      else if (autoSpeak) speak(reply); // Read the AI's reply aloud
    },
  });
  const finish = useMutation({ mutationFn: () => speakingApi.finish(id), onSuccess: updateCache });

  // Scroll to the bottom whenever the list grows, we're waiting for a reply, or feedback arrives.
  const count = conv?.messages.length ?? 0;
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [count, send.isPending, conv?.finished]);

  function toggleAutoSpeak() {
    const next = !autoSpeak;
    setAutoSpeak(next);
    try {
      localStorage.setItem(AUTO_SPEAK_KEY, next ? "on" : "off");
    } catch {
      /* Not saved; that's fine */
    }
  }

  if (isLoading) return <p className="text-slate-500">Loading conversation…</p>;
  if (error) return <ErrorText error={error} />;
  if (!conv) return null;

  const userTurns = conv.messages.filter((m) => m.role === "user").length;
  const busy = send.isPending || finish.isPending;

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <Link to="/speaking" className="text-sm text-brand-600 hover:underline">← Speaking</Link>

      <Card className="space-y-1">
        <h1 className="text-xl font-semibold">{conv.scenario.title}</h1>
        <p className="text-sm text-slate-500">
          You are <b>{conv.scenario.user_role}</b>. The AI is {conv.scenario.ai_role}.
        </p>
        <p className="text-sm"><span className="font-medium">Your goal:</span> {conv.scenario.goal}</p>
      </Card>

      {/* The chat messages */}
      <div className="space-y-3" aria-live="polite">
        {conv.messages.map((m, i) => (
          <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
            <div
              className={`max-w-[85%] rounded-2xl px-4 py-2 ${
                m.role === "user"
                  ? "rounded-br-sm bg-brand-600 text-white"
                  : "rounded-bl-sm border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900"
              }`}
            >
              <span>{m.content}</span>
              {m.role === "assistant" && <SpeakButton text={m.content} className="ml-1 px-1 align-baseline" />}
            </div>
          </div>
        ))}
        {send.isPending && (
          <div className="flex justify-start">
            <div className="rounded-2xl rounded-bl-sm border border-slate-200 bg-white px-4 py-2 text-slate-400 dark:border-slate-800 dark:bg-slate-900">
              typing…
            </div>
          </div>
        )}
      </div>

      <ErrorText error={send.error ?? finish.error} />

      {conv.finished ? (
        conv.feedback && <FeedbackCard feedback={conv.feedback} />
      ) : (
        <div className="space-y-3">
          {conv.turns_left > 0 ? (
            <SpeakOrType
              disabled={busy}
              placeholder="Say or type your reply"
              autoSubmitSpeech={voice}
              startSignal={listenSignal}
              onSubmit={(text) => send.mutate(text)}
            />
          ) : (
            <p className="text-sm text-slate-500">That's the end of this conversation. Click Finish to get your feedback.</p>
          )}
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={toggleVoice}
                aria-pressed={voice}
                className={`rounded-full border px-3 py-1 text-sm ${voice ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 bg-white dark:border-slate-700 dark:bg-slate-900"}`}
              >
                🎙 Voice chat {voice ? "on" : "off"}
              </button>
              <label className="flex items-center gap-2 text-sm text-slate-500">
                <input type="checkbox" checked={autoSpeak} onChange={toggleAutoSpeak} className="accent-brand-600" />
                Read replies aloud
              </label>
            </div>
            <span className="text-xs text-slate-400">{conv.turns_left} replies left</span>
            <Button variant="secondary" disabled={busy || userTurns === 0} onClick={() => finish.mutate()}>
              {finish.isPending ? "Getting feedback…" : "Finish & get feedback"}
            </Button>
          </div>
        </div>
      )}
      {/* An invisible marker at the very bottom. We scroll to it so the newest
          message, the reply box, or the feedback is always in view. */}
      <div ref={bottomRef} />
    </div>
  );
}

function ScoreBar({ label, score }: { label: string; score: number }) {
  return (
    <div>
      <div className="flex justify-between text-sm">
        <span>{label}</span>
        <span className="text-slate-500">{score}/5</span>
      </div>
      <div className="mt-1 h-2 rounded-full bg-slate-100 dark:bg-slate-800">
        <div className="h-2 rounded-full bg-brand-600" style={{ width: `${(score / 5) * 100}%` }} />
      </div>
    </div>
  );
}

function FeedbackCard({ feedback }: { feedback: ConversationFeedback }) {
  return (
    <Card className="space-y-5">
      <div>
        <h2 className="text-xl font-semibold">Your feedback</h2>
        <p className="mt-1">{feedback.summary}</p>
        <p className={`mt-2 text-sm font-medium ${feedback.goal_achieved ? "text-green-700 dark:text-green-400" : "text-amber-700 dark:text-amber-400"}`}>
          {feedback.goal_achieved ? "✓ You reached your goal!" : "You didn't quite reach the goal this time. Try again!"}
        </p>
      </div>

      <div className="grid gap-3 sm:grid-cols-3">
        <ScoreBar label="Grammar" score={feedback.grammar_score} />
        <ScoreBar label="Vocabulary" score={feedback.vocabulary_score} />
        <ScoreBar label="Fluency" score={feedback.fluency_score} />
      </div>

      {feedback.strengths.length > 0 && (
        <div>
          <h3 className="font-semibold">What you did well</h3>
          <ul className="mt-1 list-disc space-y-1 pl-5">
            {feedback.strengths.map((s, i) => <li key={i}>{s}</li>)}
          </ul>
        </div>
      )}

      {feedback.corrections.length > 0 && (
        <div>
          <h3 className="font-semibold">Try saying it this way</h3>
          <ul className="mt-2 space-y-3">
            {feedback.corrections.map((c, i) => (
              <li key={i} className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/50">
                <p className="text-red-600 line-through dark:text-red-400">{c.original}</p>
                <p className="font-medium text-green-700 dark:text-green-400">✓ {c.better}</p>
                <p className="mt-1 text-sm text-slate-500">{c.explanation}</p>
              </li>
            ))}
          </ul>
        </div>
      )}

      {feedback.useful_phrases.length > 0 && (
        <div>
          <h3 className="font-semibold">Useful phrases for next time</h3>
          <ul className="mt-1 space-y-1">
            {feedback.useful_phrases.map((p, i) => (
              <li key={i} className="flex items-center gap-1">
                <SpeakButton text={p} />
                <span>{p}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <Link to="/speaking"><Button>Practise another situation</Button></Link>
    </Card>
  );
}
