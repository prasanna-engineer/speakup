// SpeakButton.tsx — Reads a word aloud using the browser's built-in voice.
// (Free, no backend needed. Later we can switch to AWS Polly for better voices.)

export default function SpeakButton({ text }: { text: string }) {
  function speak() {
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "en-US";
    utterance.rate = 0.9; // A little slower than normal, easier for learners
    speechSynthesis.cancel(); // Stop anything already speaking
    speechSynthesis.speak(utterance);
  }

  return (
    <button
      type="button"
      onClick={speak}
      aria-label={`Listen to ${text}`}
      title="Listen"
      className="rounded-full p-2 text-brand-600 hover:bg-brand-50 dark:hover:bg-slate-800"
    >
      🔊
    </button>
  );
}
