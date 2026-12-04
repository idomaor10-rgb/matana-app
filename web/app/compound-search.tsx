"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import type { Compound } from "@/lib/compounds";
import DeclaredBadge from "./declared-badge";

const ALL = "";

function normalize(s: string) {
  return s.replace(/[֑-ׇ"'׳״\-]/g, "").replace(/\s+/g, " ").trim().toLowerCase();
}

export default function CompoundSearch({ compounds }: { compounds: Compound[] }) {
  const [query, setQuery] = useState("");
  const [city, setCity] = useState(ALL);
  const [declaredOnly, setDeclaredOnly] = useState(false);

  const cities = useMemo(() => [...new Set(compounds.map((c) => c.city))], [compounds]);

  const results = useMemo(() => {
    const q = normalize(query);
    return compounds.filter(
      (c) =>
        (city === ALL || c.city === city) &&
        (!declaredOnly || c.declared) &&
        (!q || normalize(`${c.name} ${c.city} ${c.planNumber} ${c.initiator}`).includes(q)),
    );
  }, [compounds, query, city, declaredOnly]);

  const byCity = useMemo(() => {
    const groups = new Map<string, Compound[]>();
    for (const c of results) groups.set(c.city, [...(groups.get(c.city) ?? []), c]);
    return [...groups.entries()];
  }, [results]);

  return (
    <section aria-label="חיפוש מתחמים">
      <div className="flex flex-col gap-3 rounded-xl border border-border bg-surface p-4 sm:flex-row sm:items-center">
        <label className="flex-1">
          <span className="sr-only">חיפוש</span>
          <input
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="חיפוש לפי עיר, שם מתחם או מספר תכנית"
            className="w-full rounded-lg border border-border px-3 py-2 outline-none focus:border-accent"
          />
        </label>
        <label className="flex items-center gap-2">
          <span className="text-sm text-muted">עיר</span>
          <select
            value={city}
            onChange={(e) => setCity(e.target.value)}
            className="rounded-lg border border-border bg-surface px-3 py-2"
          >
            <option value={ALL}>כל הארץ</option>
            {cities.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </label>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={declaredOnly}
            onChange={(e) => setDeclaredOnly(e.target.checked)}
            className="h-4 w-4 accent-[var(--accent)]"
          />
          רק מתחמים מוכרזים
        </label>
      </div>

      <p className="mt-4 text-sm text-muted" aria-live="polite">
        {results.length} מתחמים
      </p>

      {byCity.map(([cityName, list]) => (
        <div key={cityName} className="mt-4">
          <h2 className="mb-3 text-xl font-bold">{cityName}</h2>
          <ul className="grid gap-3 sm:grid-cols-2">
            {list.map((c) => (
              <li key={c.id}>
                <CompoundCard c={c} />
              </li>
            ))}
          </ul>
        </div>
      ))}

      {results.length === 0 && (
        <p className="mt-8 rounded-xl border border-dashed border-border p-6 text-center text-muted">
          לא נמצאו מתחמים. נסו מילה אחרת או בחרו &quot;כל הארץ&quot;.
        </p>
      )}
    </section>
  );
}

function CompoundCard({ c }: { c: Compound }) {
  const added = c.proposedUnits - c.existingUnits;
  return (
    <Link
      href={`/compounds/${c.id}`}
      className="block h-full rounded-xl border border-border bg-surface p-4 transition hover:border-accent hover:shadow-sm"
    >
      <div className="flex items-start justify-between gap-2">
        <h3 className="text-lg font-semibold">{c.name}</h3>
        <DeclaredBadge declared={c.declared} />
      </div>
      <p className="mt-1 text-sm text-muted">
        {c.city} · תכנית <bdi className="num">{c.planNumber}</bdi>
      </p>
      <p className="mt-3 text-sm">
        <span className="num font-semibold">{c.existingUnits.toLocaleString("he-IL")}</span> יח&quot;ד קיימות ←{" "}
        <span className="num font-semibold">{c.proposedUnits.toLocaleString("he-IL")}</span> מוצעות
        {" "}
        <span className="text-muted">
          · תוספת <span className="num">{added.toLocaleString("he-IL")}</span>
        </span>
      </p>
    </Link>
  );
}
