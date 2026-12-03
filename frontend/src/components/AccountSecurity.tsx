// AccountSecurity.tsx — Change your password, or delete your account (profile page).

import { useState, type FormEvent } from "react";
import { useMutation } from "@tanstack/react-query";

import { api, tokenStore } from "../api";
import { useAuth } from "../auth";
import { Button, ErrorText } from "./ui";

const input =
  "mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100 dark:border-slate-700 dark:bg-slate-950";

export function ChangePassword() {
  const { setUser } = useAuth();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");

  const change = useMutation({
    mutationFn: () => api.changePassword(current, next),
    onSuccess: (res) => {
      // The server gave us a NEW token (old ones stopped working), so save it.
      tokenStore.set(res.access_token);
      setUser(res.user);
      setCurrent("");
      setNext("");
    },
  });

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    change.mutate();
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-3">
      <h3 className="font-semibold">Change password</h3>
      <label className="block text-sm font-medium">
        Current password
        <input className={input} type="password" autoComplete="current-password" value={current} onChange={(e) => setCurrent(e.target.value)} required />
      </label>
      <label className="block text-sm font-medium">
        New password <span className="font-normal text-slate-500">(at least 8 characters)</span>
        <input className={input} type="password" autoComplete="new-password" minLength={8} value={next} onChange={(e) => setNext(e.target.value)} required />
      </label>
      <ErrorText error={change.error} />
      <div className="flex flex-wrap items-center gap-3">
        <Button type="submit" disabled={change.isPending}>{change.isPending ? "Saving…" : "Change password"}</Button>
        {change.isSuccess && <span className="text-sm text-green-700 dark:text-green-400">✓ Changed. Other devices have been logged out.</span>}
      </div>
    </form>
  );
}

export function DeleteAccount() {
  const { logout } = useAuth();
  const [open, setOpen] = useState(false);
  const [confirmText, setConfirmText] = useState("");
  const [password, setPassword] = useState("");

  const remove = useMutation({
    mutationFn: () => api.deleteMe(password),
    onSuccess: () => logout(), // Account is gone: clear the login and go back to the home page
  });

  if (!open) {
    return (
      <div className="space-y-2">
        <h3 className="font-semibold text-red-700 dark:text-red-400">Delete account</h3>
        <p className="text-sm text-slate-500">Permanently delete your account and everything in it: progress, words, chats and writing.</p>
        <Button variant="secondary" onClick={() => setOpen(true)} className="border-red-300 text-red-700 dark:border-red-900 dark:text-red-400">
          Delete my account…
        </Button>
      </div>
    );
  }

  // Two safety steps: type DELETE, and enter your password.
  const ready = confirmText === "DELETE" && password.length > 0;
  return (
    <form
      onSubmit={(e) => { e.preventDefault(); if (ready) remove.mutate(); }}
      className="space-y-3 rounded-xl border border-red-300 bg-red-50 p-4 dark:border-red-900 dark:bg-red-950/30"
    >
      <h3 className="font-semibold text-red-700 dark:text-red-400">Are you sure?</h3>
      <p className="text-sm">This can't be undone. All your progress will be lost.</p>
      <label className="block text-sm font-medium">
        Type <b>DELETE</b> to confirm
        <input className={input} value={confirmText} onChange={(e) => setConfirmText(e.target.value)} autoComplete="off" />
      </label>
      <label className="block text-sm font-medium">
        Your password
        <input className={input} type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} />
      </label>
      <ErrorText error={remove.error} />
      <div className="flex gap-2">
        <Button type="submit" disabled={!ready || remove.isPending} className="bg-red-600 hover:bg-red-700">
          {remove.isPending ? "Deleting…" : "Delete forever"}
        </Button>
        <Button type="button" variant="secondary" onClick={() => { setOpen(false); setConfirmText(""); setPassword(""); }}>Cancel</Button>
      </div>
    </form>
  );
}
