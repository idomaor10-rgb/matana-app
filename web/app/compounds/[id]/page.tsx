import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { getCompound, getCompounds } from "@/lib/compounds";
import { SOURCE_NAME, formatDate, formatNumber } from "@/lib/text";
import DeclaredBadge from "../../declared-badge";

type Props = { params: Promise<{ id: string }> };

export function generateStaticParams() {
  return getCompounds().map((c) => ({ id: c.id }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const c = getCompound((await params).id);
  return { title: c ? `מתחם ${c.name}, ${c.city} | Pinui Tracker` : "מתחם לא נמצא" };
}

export default async function CompoundPage({ params }: Props) {
  const c = getCompound((await params).id);
  if (!c) notFound();

  const rows: [string, React.ReactNode][] = [
    ["יוזם התכנית", c.initiator],
    ['יח"ד קיימות', <span key="e" className="num">{formatNumber(c.existingUnits)}</span>],
    ['יח"ד מוצעות', <span key="p" className="num">{formatNumber(c.proposedUnits)}</span>],
    ['תוספת יח"ד', <span key="a" className="num">{formatNumber(c.proposedUnits - c.existingUnits)}</span>],
    ["מספר תכנית", <bdi key="n" className="num">{c.planNumber}</bdi>],
    ["הבנייה התחילה", c.executionStarted ? "כן" : "לא"],
    ['היתרי בנייה (יח"ד)', c.permitsTotal === null ? "—" : <span key="h" className="num">{formatNumber(c.permitsTotal)}</span>],
  ];

  return (
    <article className="space-y-6">
      <nav className="text-sm text-muted" aria-label="פירורי לחם">
        <Link href="/" className="hover:text-accent">
          כל המתחמים
        </Link>{" "}
        › {c.city}
      </nav>

      <header className="flex flex-wrap items-center gap-3">
        <h1 className="text-3xl font-bold">מתחם {c.name}</h1>
        <DeclaredBadge declared={c.declared} />
      </header>
      <p className="text-lg text-muted">{c.city}</p>

      <dl className="divide-y divide-border rounded-xl border border-border bg-surface">
        {rows.map(([label, value]) => (
          <div key={label} className="flex justify-between gap-4 px-4 py-3">
            <dt className="text-muted">{label}</dt>
            <dd className="font-medium">{value}</dd>
          </div>
        ))}
      </dl>

      {c.mavatUrl && (
        <a
          href={c.mavatUrl}
          target="_blank"
          rel="noreferrer"
          className="inline-block rounded-lg bg-accent px-4 py-2 font-medium text-white hover:opacity-90"
        >
          לתכנית באתר מבא&quot;ת
        </a>
      )}

      <section className="rounded-xl border border-dashed border-border p-4">
        <h2 className="font-semibold">בקרוב</h2>
        <p className="mt-1 text-sm text-muted">
          שלב התכנית (הופקדה, אושרה), עסקאות אחרונות באזור והערכת שווי לנכס שלך. יתווספו אחרי שנקבל אישור
          להשתמש בנתונים מהגופים הרשמיים.
        </p>
      </section>

      <p className="text-sm text-muted">
        מקור:{" "}
        <a href={c.sourceUrl} target="_blank" rel="noreferrer" className="text-accent underline underline-offset-2">
          {SOURCE_NAME}
        </a>
        , נכון ל-{formatDate(c.fetchedAt)}.
      </p>
    </article>
  );
}
