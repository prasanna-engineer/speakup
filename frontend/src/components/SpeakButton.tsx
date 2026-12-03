// SpeakButton.tsx — Reads text aloud using the browser's built-in voice.
// (Free, no backend needed. Later we can switch to AWS Polly for better voices.)

// `export` so other files (like the conversation page) can speak text without a button.
// onEnd (optional) runs when the voice has finished, so voice chat can listen again.
export function speak(text: string, onEnd?: () => void) {
  if (!("speechSynthesis" in window)) {
    onEnd?.();
    return;
  }
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "en-US";
  utterance.rate = 0.9; // A little slower than normal, easier for learners
  utterance.onend = () => onEnd?.();
  utterance.onerror = () => onEnd?.();
  speechSynthesis.cancel(); // Stop anything already speaking
  speechSynthesis.speak(utterance);
}

// `className` lets a page change the spacing, e.g. a smaller button inside a chat bubble.
export default function SpeakButton({ text, className = "p-2" }: { text: string; className?: string }) {
  return (
    <button
      type="button"
      onClick={() => speak(text)}
      aria-label={`Listen to ${text}`}
      title="Listen"
      className={`rounded-full text-brand-600 hover:bg-brand-50 dark:hover:bg-slate-800 ${className}`}
    >
      🔊
    </button>
  );
}
