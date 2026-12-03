// LandingPage.tsx — The public home page that visitors see before they log in.
// It explains what SpeakUp does and invites people to sign up.
// No data from the server is needed, so this page is plain React + Tailwind.

import { Link } from "react-router-dom";

import { ThemeToggle } from "../components/ThemeControls";

const FEATURES = [
  { emoji: "📚", title: "Vocabulary", text: "Learn words by topic. Smart flashcards bring each word back just before you'd forget it." },
  { emoji: "✏️", title: "Grammar", text: "Short, clear lessons with practice questions, plus an AI checker for your own sentences." },
  { emoji: "🎤", title: "Speaking", text: "Read sentences aloud and see which words were understood. Role-play real situations with an AI partner." },
  { emoji: "🎧", title: "Listening", text: "Dictation and short listening texts train your ears for real, everyday English." },
  { emoji: "📖", title: "Reading", text: "Graded articles for your level. Tap any highlighted word to see its meaning and save it." },
  { emoji: "📝", title: "Writing", text: "Write about real topics and get a score, corrections and an improved version of your text." },
  { emoji: "✨", title: "AI tutor", text: "Ask what to study today. Your tutor checks your progress and sets up practice for you." },
  { emoji: "🔥", title: "Stay motivated", text: "Daily goals, streaks, badges and a weekly leaderboard keep you coming back." },
];

const STEPS = [
  { n: 1, title: "Find your level", text: "A 2-minute placement test finds where you are, from beginner (A1) to upper intermediate (B2)." },
  { n: 2, title: "Practise a little every day", text: "Short sessions work best. Pick vocabulary, grammar, speaking, listening, reading or writing." },
  { n: 3, title: "Watch yourself improve", text: "Earn XP, keep your streak, unlock badges and see the words you've mastered." },
];

const LEVELS = [
  { code: "A1", name: "Beginner" },
  { code: "A2", name: "Elementary" },
  { code: "B1", name: "Intermediate" },
  { code: "B2", name: "Upper intermediate" },
];

// The same button styles as components/ui.tsx, but as links.
const primaryBtn = "inline-block rounded-lg bg-brand-600 px-5 py-3 text-sm font-semibold text-white shadow-sm hover:bg-brand-700";
const secondaryBtn =
  "inline-block rounded-lg border border-slate-300 bg-white px-5 py-3 text-sm font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800";

export default function LandingPage() {
  return (
    <div className="min-h-screen">
      {/* Top bar for visitors */}
      <header className="border-b border-slate-200 bg-white/80 backdrop-blur dark:border-slate-800 dark:bg-slate-900/80">
        <div className="mx-auto flex max-w-5xl items-center gap-3 px-4 py-3">
          <Link to="/" className="mr-auto font-serif text-xl font-semibold text-brand-600">SpeakUp</Link>
          <ThemeToggle />
          <Link to="/login" className="rounded-lg px-3 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800">
            Log in
          </Link>
          <Link to="/register" className="rounded-lg bg-brand-600 px-3 py-2 text-sm font-semibold text-white hover:bg-brand-700">
            Sign up
          </Link>
        </div>
      </header>

      <main>
        {/* Hero: the first thing people see */}
        <section className="mx-auto grid max-w-5xl items-center gap-10 px-4 py-14 md:grid-cols-2 md:py-20">
          <div>
            <p className="mb-3 inline-block rounded-full bg-brand-50 px-3 py-1 text-xs font-medium text-brand-700 dark:bg-brand-700/20 dark:text-brand-100">
              Free English practice · A1 to B2
            </p>
            <h1 className="font-serif text-4xl font-semibold leading-tight md:text-5xl">
              Speak English with confidence, a few minutes a day.
            </h1>
            <p className="mt-4 text-lg text-slate-600 dark:text-slate-300">
              Vocabulary, grammar, speaking, listening, reading and writing in one friendly app, with an AI tutor
              that knows what you need next.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/register" className={primaryBtn}>Start learning free</Link>
              <Link to="/login" className={secondaryBtn}>I already have an account</Link>
            </div>
          </div>

          {/* A small preview of the app, built from HTML (no images needed) */}
          <div aria-hidden className="relative">
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between text-sm">
                <span className="text-slate-500">Today's goal</span>
                <span className="font-medium">🔥 7 day streak</span>
              </div>
              <p className="mt-1 font-serif text-2xl font-semibold">24 <span className="text-base font-normal text-slate-500">/ 30 XP</span></p>
              <div className="mt-2 h-2 rounded-full bg-slate-100 dark:bg-slate-800">
                <div className="h-2 w-4/5 rounded-full bg-brand-600" />
              </div>
              <div className="mt-5 space-y-2">
                <div className="max-w-[85%] rounded-2xl rounded-bl-sm border border-slate-200 px-3 py-2 text-sm dark:border-slate-700">
                  Hi there, welcome! What can I get for you today?
                </div>
                <div className="ml-auto max-w-[80%] rounded-2xl rounded-br-sm bg-brand-600 px-3 py-2 text-sm text-white">
                  Could I have a coffee, please?
                </div>
                <div className="max-w-[85%] rounded-2xl rounded-bl-sm border border-slate-200 px-3 py-2 text-sm dark:border-slate-700">
                  Of course! Would you like milk with that?
                </div>
              </div>
            </div>
            <div className="absolute -bottom-5 -left-3 rotate-[-3deg] rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-md dark:border-slate-800 dark:bg-slate-900">
              <p className="font-serif text-lg font-semibold">luggage</p>
              <p className="text-xs text-slate-500">the bags you take on a trip</p>
            </div>
            <div className="absolute -right-2 -top-4 rotate-[4deg] rounded-full bg-white px-3 py-1.5 text-sm shadow-md dark:bg-slate-900">
              🏆 New badge!
            </div>
          </div>
        </section>

        {/* Features */}
        <section className="border-y border-slate-200 bg-white py-16 dark:border-slate-800 dark:bg-slate-900">
          <div className="mx-auto max-w-5xl px-4">
            <h2 className="text-center font-serif text-3xl font-semibold">Everything you need to practise</h2>
            <p className="mx-auto mt-2 max-w-xl text-center text-slate-500">
              All four skills, plus vocabulary and grammar, in short activities that fit into your day.
            </p>
            <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {FEATURES.map((f) => (
                <div key={f.title} className="rounded-2xl border border-slate-200 bg-slate-50 p-5 dark:border-slate-800 dark:bg-slate-950">
                  <p className="text-2xl" aria-hidden>{f.emoji}</p>
                  <h3 className="mt-2 text-lg font-semibold">{f.title}</h3>
                  <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{f.text}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* How it works */}
        <section className="mx-auto max-w-5xl px-4 py-16">
          <h2 className="text-center font-serif text-3xl font-semibold">How it works</h2>
          <ol className="mt-10 grid gap-6 md:grid-cols-3">
            {STEPS.map((s) => (
              <li key={s.n} className="text-center">
                <span className="mx-auto flex h-10 w-10 items-center justify-center rounded-full bg-brand-600 font-serif text-lg font-semibold text-white">
                  {s.n}
                </span>
                <h3 className="mt-3 text-lg font-semibold">{s.title}</h3>
                <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{s.text}</p>
              </li>
            ))}
          </ol>

          <div className="mt-12 flex flex-wrap justify-center gap-2">
            {LEVELS.map((l) => (
              <span key={l.code} className="rounded-full border border-slate-200 bg-white px-4 py-1.5 text-sm dark:border-slate-800 dark:bg-slate-900">
                <b>{l.code}</b> <span className="text-slate-500">{l.name}</span>
              </span>
            ))}
          </div>
        </section>

        {/* Final call to action */}
        <section className="mx-auto max-w-5xl px-4 pb-16">
          <div className="rounded-3xl bg-brand-600 px-6 py-12 text-center text-white">
            <h2 className="font-serif text-3xl font-semibold">Ready for your first lesson?</h2>
            <p className="mx-auto mt-2 max-w-md text-brand-100">
              Create a free account, take the 2-minute placement test, and start practising today.
            </p>
            <Link to="/register" className="mt-6 inline-block rounded-lg bg-white px-5 py-3 text-sm font-semibold text-brand-700 hover:bg-brand-50">
              Start learning free
            </Link>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 py-6 text-center text-sm text-slate-500 dark:border-slate-800">
        SpeakUp · Practise English a little every day
      </footer>
    </div>
  );
}
