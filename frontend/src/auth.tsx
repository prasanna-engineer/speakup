// auth.tsx — Keeps track of "who is logged in" for the whole app.
//
// React "Context" shares a value with every component without passing it
// through each level by hand. Any component can write:
//     const { user, login, logout } = useAuth();

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api, ApiError, tokenStore, type User } from "./api";

type AuthValue = {
  user: User | null; // null = not logged in
  loading: boolean;  // true while we check a saved token on page load
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, name: string) => Promise<void>;
  logout: () => void;
  setUser: (user: User) => void; // Replace the stored user after a profile change
};

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  // useState: a value React remembers. Changing it re-draws the screen.
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const queryClient = useQueryClient();

  // useEffect with [] runs once, when the app first opens.
  // If a token was saved earlier, ask the backend who it belongs to.
  useEffect(() => {
    if (!tokenStore.get()) {
      setLoading(false);
      return;
    }
    api
      .me()
      .then(setUser)
      // Forget the token ONLY if the server says it's invalid (401). If the server is just
      // restarting or the internet dropped, keep it, so a refresh logs you straight back in.
      .catch((err) => {
        if (err instanceof ApiError && err.status === 401) tokenStore.clear();
      })
      .finally(() => setLoading(false));
  }, []);

  async function login(email: string, password: string) {
    const res = await api.login(email, password);
    tokenStore.set(res.access_token);
    setUser(res.user);
  }

  async function register(email: string, password: string, name: string) {
    const res = await api.register(email, password, name);
    tokenStore.set(res.access_token);
    setUser(res.user);
  }

  function logout() {
    tokenStore.clear();
    queryClient.clear(); // Forget cached data so the next user doesn't see it
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, setUser }}>{children}</AuthContext.Provider>
  );
}

// A "custom hook": a function starting with "use" that other components call.
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside <AuthProvider>");
  return ctx;
}
