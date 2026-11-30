import { getCompounds, summarize } from "@/lib/compounds";
import { SOURCE_NAME, formatDate, formatNumber } from "@/lib/text";
import CompoundSearch from "./compound-search";

export default function Home() {
  const compounds = getCompounds();
  const s = summarize(compounds);
  const latest = compounds.map((c) => c.fetchedAt).sort().at(-1);

  return (
    <div className="space-y-8">
      <section>
        <h1 className="text-3xl font-bold leading-tight sm:text-4xl">
          כל מתחמי הפינוי-בינוי בישראל, במקום אחד
        </h1>
        <p className="mt-3 max-w-2xl text-lg text-muted">
          חיפוש לפי עיר, שם מתחם או מספר תכנית. לכל מתחם: מצב ההכרזה, היקף הבנייה וקישור לתכנית במבא&quot;ת.
        </p>
      </section>

      <section className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
        גרסת הדגמה: כרגע נטענו נתוני {s.cities === 1 ? "יישוב אחד" : `${s.cities} יישובים`} ({s.compounds} מתחמים).
        שאר הארץ יתווסף אחרי שנקבל מ{SOURCE_NAME} את הרשימה המלאה ואישור להשתמש בה.
      </section>

      <dl className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Stat label="מתחמים" value={formatNumber(s.compounds)} />
        <Stat label="מתחמים מוכרזים" value={formatNumber(s.declared)} />
        <Stat label='יח"ד קיימות' value={formatNumber(s.existingUnits)} />
        <Stat label='יח"ד מוצעות' value={formatNumber(s.proposedUnits)} />
      </dl>

      <CompoundSearch compounds={compounds} />

      {latest && (
        <p className="text-sm text-muted">
          מקור:{" "}
          <a
            href={compounds[0].sourceUrl}
            className="text-accent underline underline-offset-2"
            target="_blank"
            rel="noreferrer"
          >
            {SOURCE_NAME}
          </a>
          , נכון ל-{formatDate(latest)}.
        </p>
      )}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-border bg-surface p-4">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="num mt-1 text-2xl font-bold">{value}</dd>
    </div>
  );
}
