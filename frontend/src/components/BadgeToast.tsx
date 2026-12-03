// BadgeToast.tsx — A small pop-up that celebrates a newly earned badge, on any page.
//
// It doesn't fetch anything itself: it watches the ["progress"] data that the
// top bar and dashboard already load. When that data says new_badges, we show them.

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";

import { progressApi, type Badge } from "../api";
import { useAuth } from "../auth";

export default function BadgeToast() {
  const { user } = useAuth();
  const { data } = useQuery({ queryKey: ["progress"], queryFn: progressApi.summary, enabled: !!user?.placement_done });
  const [shown, setShown] = useState<Badge[]>([]);

  useEffect(() => {
    if (!data?.new_badges.length) return;
    setShown(data.new_badges);
    const timer = setTimeout(() => setShown([]), 6000); // Hide after 6 seconds
    return () => clearTimeout(timer); // Cleanup if new data arrives before then
  }, [data]);

  if (!shown.length) return null;
  return (
    <div role="status" className="fixed bottom-4 left-1/2 z-50 w-[calc(100%-2rem)] max-w-sm -translate-x-1/2 space-y-2">
      {shown.map((b) => (
        <div key={b.key} className="flex items-center gap-3 rounded-2xl border border-brand-500/40 bg-white p-4 shadow-lg dark:bg-slate-900">
          <span className="text-3xl">{b.emoji}</span>
          <div className="min-w-0 flex-1">
            <p className="font-serif font-semibold">New badge: {b.name}</p>
            <p className="text-sm text-slate-500">{b.description}</p>
          </div>
          <button onClick={() => setShown([])} aria-label="Close" className="text-slate-400 hover:text-slate-600">✕</button>
        </div>
      ))}
    </div>
  );
}
