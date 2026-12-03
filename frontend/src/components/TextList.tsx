// TextList.tsx — A grid of listening or reading texts (used by both pages).

import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { practiceApi, type TextKind } from "../api";
import { Card, ErrorText } from "./ui";

export default function TextList({ kind }: { kind: TextKind }) {
  const { data: texts, isLoading, error } = useQuery({ queryKey: ["texts", kind], queryFn: () => practiceApi.texts(kind) });

  if (isLoading) return <p className="text-slate-500">Loading…</p>;
  return (
    <>
      <ErrorText error={error} />
      <div className="grid gap-4 sm:grid-cols-2">
        {texts?.map((t) => (
          <Link key={t.slug} to={`/${kind}/${t.slug}`} className="group">
            <Card className="h-full transition group-hover:border-brand-500">
              <div className="flex items-center justify-between">
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium dark:bg-slate-800">{t.level}</span>
                {t.best_correct !== null && (
                  <span className={`text-xs font-medium ${t.best_correct === t.question_count ? "text-green-700 dark:text-green-400" : "text-slate-500"}`}>
                    Best: {t.best_correct}/{t.question_count}
                  </span>
                )}
              </div>
              <h3 className="mt-2 text-lg font-semibold">{t.title}</h3>
              <p className="text-sm text-slate-500">{t.question_count} questions</p>
            </Card>
          </Link>
        ))}
      </div>
    </>
  );
}
