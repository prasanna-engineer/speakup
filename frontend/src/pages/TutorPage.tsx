// TutorPage.tsx — Chat with the AI tutor agent.
// The tutor can look at your progress and act in the app (e.g. add words to your deck).

import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";

import { tutorApi, type TutorConversation } from "../api";
import Markdown from "../components/Markdown";
import SpeakOrType from "../components/SpeakOrType";
import { speak } from "../components/SpeakButton";
import { loadVoiceChat, saveVoiceChat } from "../voiceSetting";
import { Button, ErrorText } from "../components/ui";

const SUGGESTIONS = [
  "What should I study today?",
  "I have a job interview soon. Help me prepare.",
  "Add 5 new travel words to my deck.",
  "Why is “I have went” wrong?",
];

// Friendly names for the tools, shown under the tutor's answer.
const TOOL_LABELS: Record<string, string> = {
  get_my_progress: "checked your progress",
  find_words: "searched words",
  add_words_to_deck: "added words to your deck",
  list_grammar_lessons: "looked at grammar lessons",
  list_speaking_scenarios: "looked at speaking practice",
};

export default function TutorPage() {
  const queryClient = useQueryClient();
  const bottomRef = useRef<HTMLDivElement>(null);
  // ?ask=... in the URL (from the dashboard card) sends a question automatically.
  const [searchParams, setSearchParams] = useSearchParams();

  const { data: conv, isLoading, error } = useQuery({ queryKey: ["tutor"], queryFn: tutorApi.conversation });

  const updateCache = (c: TutorConversation) => queryClient.setQueryData(["tutor"], c);

  // Voice chat: you speak, it sends, the tutor's reply is read aloud, then the mic opens again.
  const [voice, setVoice] = useState(loadVoiceChat);
  const [listenSignal, setListenSignal] = useState(0);
  function toggleVoice() {
    const next = !voice;
    setVoice(next);
    saveVoiceChat(next);
  }

  const send = useMutation({
    mutationFn: tutorApi.send,
    onSuccess: (c) => {
      updateCache(c);
      // The tutor may have added words, so refresh anything that shows the deck.
      for (const key of ["stats", "words", "topics", "due"]) queryClient.invalidateQueries({ queryKey: [key] });
      const last = c.messages[c.messages.length - 1];
      if (voice && last?.role === "assistant") {
        // Read the reply aloud, and when it finishes, start listening for the next question.
        speak(last.content, () => setListenSignal((n) => n + 1));
      }
    },
  });
  const newChat = useMutation({ mutationFn: tutorApi.newChat, onSuccess: updateCache });

  // Auto-send the ?ask= question once, then remove it from the URL so a refresh doesn't resend it.
  const ask = searchParams.get("ask");
  useEffect(() => {
    if (ask && conv && !send.isPending) {
      setSearchParams({}, { replace: true });
      send.mutate(ask);
    }
    // We only want this to run when `ask` appears and the chat has loaded.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ask, conv?.id]);

  const count = conv?.messages.length ?? 0;
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [count, send.isPending]);

  if (isLoading) return <p className="text-slate-500">Loading…</p>;
  if (error) return <ErrorText error={error} />;
  if (!conv) return null;

  // While a message is being answered, show it straight away (before the server replies).
  const pendingText = send.isPending ? send.variables : null;

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-semibold">Your AI tutor</h1>
            <button
              type="button"
              onClick={toggleVoice}
              aria-pressed={voice}
              className={`rounded-full border px-3 py-1 text-sm ${voice ? "border-brand-600 bg-brand-600 text-white" : "border-slate-300 bg-white dark:border-slate-700 dark:bg-slate-900"}`}
            >
              🎙 Voice chat {voice ? "on" : "off"}
            </button>
          </div>
          <p className="text-slate-500">Ask anything about learning English. The tutor can check your progress and set up practice for you.</p>
        </div>
        {conv.messages.length > 0 && (
          <Button variant="secondary" disabled={send.isPending || newChat.isPending} onClick={() => newChat.mutate()}>
            New chat
          </Button>
        )}
      </div>

      {conv.messages.length === 0 && !pendingText && (
        <div className="flex flex-wrap gap-2">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => send.mutate(s)}
              disabled={send.isPending}
              className="rounded-full border border-slate-300 bg-white px-3 py-1.5 text-sm hover:border-brand-500 dark:border-slate-700 dark:bg-slate-900"
            >
              {s}
            </button>
          ))}
        </div>
      )}

      <div className="space-y-3" aria-live="polite">
        {conv.messages.map((m, i) =>
          m.role === "user" ? (
            <div key={i} className="flex justify-end">
              <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-brand-600 px-4 py-2 text-white">{m.content}</div>
            </div>
          ) : (
            <div key={i} className="flex justify-start">
              <div className="max-w-[90%] space-y-2 rounded-2xl rounded-bl-sm border border-slate-200 bg-white px-4 py-3 dark:border-slate-800 dark:bg-slate-900">
                <Markdown text={m.content} />
                {m.tools_used.length > 0 && (
                  <p className="text-xs text-slate-400">
                    🛠 {m.tools_used.map((t) => TOOL_LABELS[t] ?? t).join(" · ")}
                  </p>
                )}
              </div>
            </div>
          ),
        )}
        {pendingText && (
          <>
            <div className="flex justify-end">
              <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-brand-600 px-4 py-2 text-white opacity-80">{pendingText}</div>
            </div>
            <div className="flex justify-start">
              <div className="rounded-2xl rounded-bl-sm border border-slate-200 bg-white px-4 py-2 text-slate-400 dark:border-slate-800 dark:bg-slate-900">
                Thinking and checking your progress…
              </div>
            </div>
          </>
        )}
      </div>

      <ErrorText error={send.error ?? newChat.error} />

      {conv.messages_left > 0 ? (
        <>
          <SpeakOrType
            disabled={send.isPending}
            placeholder="Ask your tutor…"
            autoSubmitSpeech={voice}
            startSignal={listenSignal}
            onSubmit={(text) => send.mutate(text)}
          />
          {voice && (
            <p className="text-xs text-slate-500">Voice chat is on: speak, and the tutor answers out loud. Use headphones so the tutor doesn't hear itself.</p>
          )}
        </>
      ) : (
        <p className="text-sm text-slate-500">This chat is full. Click “New chat” to keep going.</p>
      )}
      <div ref={bottomRef} />
    </div>
  );
}
