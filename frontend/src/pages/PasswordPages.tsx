// PasswordPages.tsx — "Forgot password" (ask for a link) and "Reset password" (use the link).

import { useState, type FormEvent, type ReactNode } from "react";
import { useMutation } from "@tanstack/react-query";
import { Link, useSearchParams } from "react-router-dom";

import { api } from "../api";
import { Button, Card, ErrorText } from "../components/ui";

const input =
  "mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100 dark:border-slate-700 dark:bg-slate-950";

// The same simple frame as the login page.
function Frame({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="mx-auto mt-10 max-w-sm">
      <h1 className="mb-6 text-center text-3xl font-semibold text-brand-600"><Link to="/">SpeakUp</Link></h1>
      <Card className="space-y-4">
        <h2 className="text-xl font-semibold">{title}</h2>
        {children}
      </Card>
      <p className="mt-4 text-center text-sm"><Link to="/login" className="text-brand-600 hover:underline">← Back to log in</Link></p>
    </div>
  );
}

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const send = useMutation({ mutationFn: () => api.forgotPassword(email) });

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    send.mutate();
  }

  return (
    <Frame title="Forgot your password?">
      {send.isSuccess ? (
        <p className="text-sm">
          📬 {send.data.message} Check your inbox (and spam folder). The link works for 1 hour.
        </p>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          <p className="text-sm text-slate-500">Enter your email and we'll send you a link to choose a new password.</p>
          <label className="block text-sm font-medium">
            Email
            <input className={input} type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>
          <ErrorText error={send.error} />
          <Button type="submit" disabled={send.isPending} className="w-full">{send.isPending ? "Sending…" : "Send reset link"}</Button>
        </form>
      )}
    </Frame>
  );
}

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const token = params.get("token") ?? ""; // From the link: /reset-password?token=...
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const reset = useMutation({ mutationFn: () => api.resetPassword(token, password) });

  const mismatch = repeat.length > 0 && password !== repeat;

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!mismatch) reset.mutate();
  }

  if (!token) {
    return (
      <Frame title="Reset password">
        <p className="text-sm">This link is incomplete. Please open the link from your email again, or <Link to="/forgot-password" className="text-brand-600 hover:underline">ask for a new one</Link>.</p>
      </Frame>
    );
  }

  return (
    <Frame title="Choose a new password">
      {reset.isSuccess ? (
        <div className="space-y-3">
          <p className="text-sm">✓ {reset.data.message}</p>
          <Link to="/login"><Button className="w-full">Log in</Button></Link>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-4">
          <label className="block text-sm font-medium">
            New password <span className="font-normal text-slate-500">(at least 8 characters)</span>
            <input className={input} type="password" autoComplete="new-password" minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} required />
          </label>
          <label className="block text-sm font-medium">
            Repeat it
            <input className={input} type="password" autoComplete="new-password" value={repeat} onChange={(e) => setRepeat(e.target.value)} required />
          </label>
          {mismatch && <p className="text-sm text-amber-700 dark:text-amber-400">The two passwords don't match yet.</p>}
          <ErrorText error={reset.error} />
          {reset.error && (
            <p className="text-sm"><Link to="/forgot-password" className="text-brand-600 hover:underline">Ask for a new link</Link></p>
          )}
          <Button type="submit" disabled={reset.isPending || mismatch} className="w-full">{reset.isPending ? "Saving…" : "Save new password"}</Button>
        </form>
      )}
    </Frame>
  );
}
