// AuthPage.tsx — One page for both "Log in" and "Create account".
// The `mode` prop decides which one we show.

import { useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import { useAuth } from "../auth";
import { Button, Card, ErrorText } from "../components/ui";

export default function AuthPage({ mode }: { mode: "login" | "register" }) {
  const { user, login, register } = useAuth();
  const navigate = useNavigate();

  // One state variable per input box. "Controlled inputs": React holds the value.
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  if (user) return <Navigate to="/" replace />; // Already logged in

  const isRegister = mode === "register";

  async function handleSubmit(e: FormEvent) {
    e.preventDefault(); // Stop the browser's default "reload the page" on form submit
    setError(null);
    setBusy(true);
    try {
      if (isRegister) await register(email, password, name);
      else await login(email, password);
      navigate("/");
    } catch (err) {
      setError(err);
    } finally {
      setBusy(false);
    }
  }

  const input =
    "mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100 dark:border-slate-700 dark:bg-slate-950";

  return (
    <div className="mx-auto mt-10 max-w-sm">
      {/* The logo goes back to the home page */}
      <h1 className="mb-1 text-center text-3xl font-semibold text-brand-600">
        <Link to="/">SpeakUp</Link>
      </h1>
      <p className="mb-6 text-center text-slate-500">Practise English a little every day.</p>
      <Card>
        <form onSubmit={handleSubmit} className="space-y-4">
          <h2 className="text-xl font-semibold">{isRegister ? "Create your account" : "Welcome back"}</h2>

          {/* {condition && <X/>} shows X only when the condition is true */}
          {isRegister && (
            <label className="block text-sm font-medium">
              Your name
              <input className={input} value={name} onChange={(e) => setName(e.target.value)} required />
            </label>
          )}
          <label className="block text-sm font-medium">
            Email
            <input className={input} type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>
          <label className="block text-sm font-medium">
            Password {isRegister && <span className="font-normal text-slate-500">(at least 8 characters)</span>}
            <input
              className={input}
              type="password"
              autoComplete={isRegister ? "new-password" : "current-password"}
              minLength={isRegister ? 8 : undefined}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </label>

          {!isRegister && (
            <p className="-mt-2 text-right text-sm">
              <Link to="/forgot-password" className="text-brand-600 hover:underline">Forgot password?</Link>
            </p>
          )}
          <ErrorText error={error} />
          <Button type="submit" disabled={busy} className="w-full">
            {busy ? "Please wait…" : isRegister ? "Create account" : "Log in"}
          </Button>

          <p className="text-center text-sm text-slate-500">
            {isRegister ? "Already have an account? " : "New here? "}
            <Link to={isRegister ? "/login" : "/register"} className="font-medium text-brand-600 hover:underline">
              {isRegister ? "Log in" : "Create an account"}
            </Link>
          </p>
        </form>
      </Card>
    </div>
  );
}
