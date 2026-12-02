// useSpeechRecognition.ts — A custom hook that turns your voice into text,
// using the speech recogniser built into the browser (free, no backend needed).
//
// Works in Chrome, Edge and Safari. Firefox doesn't support it yet, so the
// pages always offer "type instead" as a backup.
//
// Usage:
//   const speech = useSpeechRecognition({ onFinal: (text) => ... });
//   speech.supported   can this browser do it?
//   speech.listening   is the mic on right now?
//   speech.interim     words heard so far (updates live while you talk)
//   speech.start() / speech.stop()

import { useEffect, useRef, useState } from "react";

// TypeScript doesn't ship types for the speech API, so we describe the parts we use.
type RecognitionResultList = ArrayLike<{ isFinal: boolean; 0: { transcript: string } }>;
type Recognition = {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  start: () => void;
  stop: () => void;
  onresult: ((e: { results: RecognitionResultList }) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
};
type RecognitionConstructor = new () => Recognition;

// Chrome and Safari still use the "webkit" prefixed name.
function getRecognitionClass(): RecognitionConstructor | undefined {
  const w = window as unknown as { SpeechRecognition?: RecognitionConstructor; webkitSpeechRecognition?: RecognitionConstructor };
  return w.SpeechRecognition ?? w.webkitSpeechRecognition;
}

const ERROR_MESSAGES: Record<string, string> = {
  "not-allowed": "Microphone access was blocked. Allow it in your browser's address bar, or type instead.",
  "service-not-allowed": "Speech recognition isn't allowed in this browser. Please type instead.",
  "no-speech": "I didn't hear anything. Try again and speak a little louder.",
  "audio-capture": "No microphone was found. Please type instead.",
  network: "Speech recognition needs an internet connection. Please type instead.",
};

export function useSpeechRecognition({ onFinal }: { onFinal: (text: string) => void }) {
  const Recognition = getRecognitionClass();
  const [listening, setListening] = useState(false);
  const [interim, setInterim] = useState("");
  const [error, setError] = useState<string | null>(null);

  // useRef keeps a value between re-draws WITHOUT causing a re-draw when it changes.
  const recognitionRef = useRef<Recognition | null>(null);
  const finalTextRef = useRef("");
  const onFinalRef = useRef(onFinal);
  onFinalRef.current = onFinal; // Always call the newest callback

  // Clean up: if the page closes while listening, stop the mic.
  useEffect(() => () => recognitionRef.current?.stop(), []);

  function start() {
    if (!Recognition || listening) return;
    const rec = new Recognition();
    rec.lang = "en-US";
    rec.interimResults = true; // Give us words while the person is still speaking
    rec.continuous = false;    // Stop automatically after one sentence/pause

    rec.onresult = (e) => {
      let finalText = "";
      let liveText = "";
      // `results` holds every piece heard so far. Final pieces won't change any more.
      for (const result of Array.from(e.results)) {
        if (result.isFinal) finalText += result[0].transcript;
        else liveText += result[0].transcript;
      }
      finalTextRef.current = finalText;
      setInterim((finalText + " " + liveText).trim());
    };
    rec.onerror = (e) => {
      // "aborted" just means we stopped it ourselves.
      if (e.error !== "aborted") setError(ERROR_MESSAGES[e.error] ?? "Speech recognition stopped. Please try again.");
    };
    rec.onend = () => {
      setListening(false);
      setInterim("");
      const text = finalTextRef.current.trim();
      if (text) onFinalRef.current(text);
    };

    finalTextRef.current = "";
    setError(null);
    setInterim("");
    recognitionRef.current = rec;
    rec.start();
    setListening(true);
  }

  function stop() {
    recognitionRef.current?.stop(); // onend will run and deliver the final text
  }

  return { supported: !!Recognition, listening, interim, error, start, stop };
}
