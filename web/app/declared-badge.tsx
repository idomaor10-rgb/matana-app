export default function DeclaredBadge({ declared }: { declared: boolean }) {
  return declared ? (
    <span className="shrink-0 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-800 ring-1 ring-emerald-200">
      מוכרז
    </span>
  ) : (
    <span className="shrink-0 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700 ring-1 ring-slate-200">
      לא מוכרז
    </span>
  );
}
