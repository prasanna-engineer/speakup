// ReadingPage.tsx — Graded reading articles.

import TextList from "../components/TextList";

export default function ReadingPage() {
  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold">Reading</h1>
        <p className="text-slate-500">
          Short articles for each level. Tap a <span className="border-b-2 border-dotted border-brand-500">highlighted word</span> to
          see its meaning and save it to your deck.
        </p>
      </div>
      <TextList kind="reading" />
    </div>
  );
}
