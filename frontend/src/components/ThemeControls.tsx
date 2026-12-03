// ThemeControls.tsx — Two ways to change the look:
//   <ThemeToggle />        a small button for the top bar: Light → Dark → Device → Light...
//   <AppearanceSettings /> the full choice (mode + accent colour) for the profile page

import { ACCENTS, useTheme, type ThemeMode } from "../theme";

const MODES: { value: ThemeMode; label: string; icon: string }[] = [
  { value: "light", label: "Light", icon: "☀️" },
  { value: "dark", label: "Dark", icon: "🌙" },
  { value: "system", label: "Match my device", icon: "💻" },
];

export function ThemeToggle() {
  const { mode, setMode } = useTheme();
  const index = MODES.findIndex((m) => m.value === mode);
  const current = MODES[index];
  const next = MODES[(index + 1) % MODES.length]; // % wraps back to the first one

  return (
    <button
      type="button"
      onClick={() => setMode(next.value)}
      title={`Theme: ${current.label}. Click for ${next.label}.`}
      aria-label={`Theme: ${current.label}. Switch to ${next.label}.`}
      className="rounded-lg px-2 py-1.5 text-base hover:bg-slate-100 dark:hover:bg-slate-800"
    >
      {current.icon}
    </button>
  );
}

export function AppearanceSettings() {
  const { mode, setMode, accent, setAccent } = useTheme();

  return (
    <div className="space-y-4">
      <fieldset>
        <legend className="text-sm font-medium">Theme</legend>
        {/* A "segmented control": three buttons that behave like one choice */}
        <div className="mt-2 grid grid-cols-3 gap-1 rounded-xl bg-slate-100 p-1 dark:bg-slate-800">
          {MODES.map((m) => (
            <button
              key={m.value}
              type="button"
              onClick={() => setMode(m.value)}
              aria-pressed={mode === m.value}
              className={`rounded-lg px-2 py-2 text-sm font-medium ${
                mode === m.value ? "bg-white shadow-sm dark:bg-slate-950" : "text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-white"
              }`}
            >
              {m.icon}
              {/* Full label on wider screens, a shorter one on phones */}
              <span className="ml-1 hidden sm:inline">{m.label}</span>
              <span className="ml-1 sm:hidden">{m.value === "system" ? "Device" : m.label}</span>
            </button>
          ))}
        </div>
      </fieldset>

      <fieldset>
        <legend className="text-sm font-medium">Accent colour</legend>
        <div className="mt-2 flex flex-wrap gap-3">
          {ACCENTS.map((a) => (
            <button
              key={a.value}
              type="button"
              onClick={() => setAccent(a.value)}
              aria-pressed={accent === a.value}
              className={`flex items-center gap-2 rounded-full border px-3 py-1.5 text-sm ${
                accent === a.value ? "border-slate-900 dark:border-white" : "border-slate-300 hover:border-slate-500 dark:border-slate-700"
              }`}
            >
              <span className="h-4 w-4 rounded-full" style={{ backgroundColor: a.swatch }} aria-hidden />
              {a.label}
            </button>
          ))}
        </div>
      </fieldset>
      <p className="text-xs text-slate-500">Saved on this device only.</p>
    </div>
  );
}
