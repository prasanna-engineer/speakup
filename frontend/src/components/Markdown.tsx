// Markdown.tsx — Shows the tutor's simple Markdown: **bold**, "- " bullet lists, and [links](/page).
//
// Why not just use innerHTML? Because text from an AI (or any outside source) could
// contain HTML or scripts. Here we only ever create React elements, so nothing
// in the text can run as code. Links are only allowed to our own pages (starting with "/").

import { Fragment, type ReactNode } from "react";
import { Link } from "react-router-dom";

// Matches **bold** or [text](url). The "g" flag finds every match, not just the first.
const INLINE = /\*\*(.+?)\*\*|\[([^\]]+)\]\(([^)\s]+)\)/g;

function renderInline(text: string): ReactNode[] {
  const parts: ReactNode[] = [];
  let last = 0;
  for (const match of text.matchAll(INLINE)) {
    const index = match.index ?? 0;
    if (index > last) parts.push(text.slice(last, index)); // Plain text before the match
    const [whole, bold, linkText, href] = match;
    if (bold !== undefined) {
      parts.push(<strong key={index}>{bold}</strong>);
    } else if (href.startsWith("/") && !href.startsWith("//")) {
      parts.push(
        <Link key={index} to={href} className="font-medium text-brand-600 underline underline-offset-2 hover:text-brand-700">
          {linkText}
        </Link>,
      );
    } else {
      parts.push(linkText); // Outside link: show the words only, never a clickable link
    }
    last = index + whole.length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return parts;
}

export default function Markdown({ text }: { text: string }) {
  // Group lines into paragraphs and bullet lists.
  const blocks: { type: "p" | "ul"; lines: string[] }[] = [];
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line) continue;
    const bullet = /^[-*] /.test(line) || /^\d+\. /.test(line);
    const content = bullet ? line.replace(/^([-*]|\d+\.) /, "") : line;
    const type = bullet ? "ul" : "p";
    const prev = blocks[blocks.length - 1];
    if (type === "ul" && prev?.type === "ul") prev.lines.push(content);
    else blocks.push({ type, lines: [content] });
  }

  return (
    <div className="space-y-2">
      {blocks.map((block, i) =>
        block.type === "ul" ? (
          <ul key={i} className="list-disc space-y-1 pl-5">
            {block.lines.map((l, j) => <li key={j}>{renderInline(l)}</li>)}
          </ul>
        ) : (
          <Fragment key={i}>
            {block.lines.map((l, j) => <p key={j}>{renderInline(l)}</p>)}
          </Fragment>
        ),
      )}
    </div>
  );
}
