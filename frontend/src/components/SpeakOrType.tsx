// SpeakOrType.tsx — An input box with a microphone button.
// Speak (if the browser supports it) OR type, then send.
//
// Props:
//   onSubmit         called with the final text
//   autoSubmitSpeech true  → send as soon as you finish speaking (read-aloud)
//                    false → put the words in the box so you can check them first (chat)

import { useEffect, useState, type FormEvent } from "react";

import { useSpeechRecognition } from "../hooks/useSpeechRecognition";
import { Button, ErrorText } from "./ui";

type Props = {
  onSubmit: (text: string) => void;
  disabled?: boolean;
  autoSubmitSpeech?: boolean;
  placeholder?: string;
  submitLabel?: string;
  // Each new value (e.g. a counter) makes the microphone start listening. Used by voice chat.
  startSignal?: number;
};

export default function SpeakOrType({
  onSubmit,
  disabled = false,
  autoSubmitSpeech = false,
  placeholder = "Type here…",
  submitLabel = "Send",
  startSignal,
}: Props) {
  const [text, setText] = useState("");

  const speech = useSpeechRecognition({
    onFinal: (heard) => {
      if (autoSubmitSpeech) onSubmit(heard);
      // prev => ... uses the latest value, adding a space only if there was text already.
      else setText((prev) => (prev ? `${prev} ${heard}` : heard));
    },
  });

  useEffect(() => {
    if (startSignal && speech.supported && !disabled) speech.start();
    // Only when the signal changes; speech and disabled are read fresh inside start().
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [startSignal]);

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const trimmed = text.trim();
    if (!trimmed || disabled) return;
    onSubmit(trimmed);
    setText("");
  }

  return (
    <div className="space-y-2">
      <form onSubmit={handleSubmit} className="flex gap-2">
        {speech.supported && (
          <button
            type="button"
            onClick={speech.listening ? speech.stop : speech.start}
            disabled={disabled}
            aria-label={speech.listening ? "Stop listening" : "Start speaking"}
            title={speech.listening ? "Stop" : "Speak"}
            className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-lg text-white transition disabled:opacity-50 ${
              speech.listening ? "animate-pulse bg-red-600" : "bg-brand-600 hover:bg-brand-700"
            }`}
          >
            {speech.listening ? "■" : "🎤"}
          </button>
        )}
        <input
          // While listening, show the live words; otherwise the typed text.
          value={speech.listening ? speech.interim : text}
          onChange={(e) => setText(e.target.value)}
          readOnly={speech.listening}
          disabled={disabled}
          maxLength={500}
          placeholder={speech.listening ? "Listening…" : placeholder}
          aria-label={placeholder}
          className="min-w-0 flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100 dark:border-slate-700 dark:bg-slate-950"
        />
        <Button type="submit" disabled={disabled || speech.listening || !text.trim()}>
          {submitLabel}
        </Button>
      </form>
      {speech.error && <ErrorText error={new Error(speech.error)} />}
      {!speech.supported && (
        <p className="text-xs text-slate-500">
          Your browser can't listen to speech, so please type instead. (Chrome, Edge and Safari support the microphone.)
        </p>
      )}
    </div>
  );
}
