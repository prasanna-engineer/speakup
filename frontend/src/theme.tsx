// theme.tsx — Light / dark mode and the accent colour.
//
// The choice is saved in this browser (localStorage), so each device keeps its own
// setting. It works by setting two attributes on the <html> tag:
//     data-theme="light" | "dark"           → index.css switches every dark: class
//     data-accent="ocean" | "forest" | ...  → index.css swaps the brand colours
//
// Usage in any component:   const { mode, setMode, accent, setAccent } = useTheme();

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

export type ThemeMode = "light" | "dark" | "system";
export type Accent = "clay" | "ocean" | "forest" | "plum";

export const ACCENTS: { value: Accent; label: string; swatch: string }[] = [
  { value: "clay", label: "Clay", swatch: "#c96442" },
  { value: "ocean", label: "Ocean", swatch: "#2b6cb0" },
  { value: "forest", label: "Forest", swatch: "#2f7a4d" },
  { value: "plum", label: "Plum", swatch: "#834a98" },
];

const MODE_KEY = "speakup_theme";
const ACCENT_KEY = "speakup_accent";

// localStorage can be blocked (private windows, strict settings), so always use try/catch.
function read<T extends string>(key: string, allowed: readonly T[], fallback: T): T {
  try {
    const value = localStorage.getItem(key) as T | null;
    return value && allowed.includes(value) ? value : fallback;
  } catch {
    return fallback;
  }
}
function write(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* Not saved; the theme still works until the page is closed */
  }
}

const systemPrefersDark = () => window.matchMedia("(prefers-color-scheme: dark)").matches;

type ThemeValue = {
  mode: ThemeMode;           // What the user picked
  resolved: "light" | "dark"; // What's actually showing ("system" becomes light or dark)
  accent: Accent;
  setMode: (m: ThemeMode) => void;
  setAccent: (a: Accent) => void;
};

const ThemeContext = createContext<ThemeValue | null>(null);

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [mode, setModeState] = useState<ThemeMode>(() => read(MODE_KEY, ["light", "dark", "system"] as const, "system"));
  const [accent, setAccentState] = useState<Accent>(() => read(ACCENT_KEY, ["clay", "ocean", "forest", "plum"] as const, "clay"));
  const [systemDark, setSystemDark] = useState(systemPrefersDark);

  // Follow the device if it switches between light and dark (e.g. at sunset).
  useEffect(() => {
    const media = window.matchMedia("(prefers-color-scheme: dark)");
    const onChange = () => setSystemDark(media.matches);
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange); // Cleanup when unmounted
  }, []);

  const resolved = mode === "system" ? (systemDark ? "dark" : "light") : mode;

  // Apply the choice to <html> whenever it changes.
  useEffect(() => {
    const root = document.documentElement;
    root.dataset.theme = resolved; // dataset.theme sets the data-theme attribute
    if (accent === "clay") delete root.dataset.accent; // Clay is the default in index.css
    else root.dataset.accent = accent;
  }, [resolved, accent]);

  function setMode(m: ThemeMode) {
    setModeState(m);
    write(MODE_KEY, m);
  }
  function setAccent(a: Accent) {
    setAccentState(a);
    write(ACCENT_KEY, a);
  }

  return (
    <ThemeContext.Provider value={{ mode, resolved, accent, setMode, setAccent }}>{children}</ThemeContext.Provider>
  );
}

export function useTheme() {
  const ctx = useContext(ThemeContext);
  if (!ctx) throw new Error("useTheme must be used inside <ThemeProvider>");
  return ctx;
}
