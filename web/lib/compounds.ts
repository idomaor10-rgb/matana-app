// Compound data for the demo: every db/seed/compounds_*.csv file, one file per city.
// Adding a city = adding a CSV with the same columns. Read at build time (server only).
import "server-only";
import fs from "node:fs";
import path from "node:path";

export type Compound = {
  id: string;
  city: string;
  name: string;
  initiator: string;
  declared: boolean;
  existingUnits: number;
  proposedUnits: number;
  planNumber: string;
  executionStarted: boolean;
  permitsTotal: number | null;
  mavatUrl: string | null;
  sourceUrl: string;
  fetchedAt: string; // YYYY-MM-DD
};

const SEED_DIR = path.join(process.cwd(), "..", "db", "seed");

/** Minimal CSV parser: quoted fields, escaped quotes, commas and newlines inside quotes. */
export function parseCsv(text: string): Record<string, string>[] {
  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let inQuotes = false;
  const src = text.replace(/^﻿/, "");
  for (let i = 0; i < src.length; i++) {
    const ch = src[i];
    if (inQuotes) {
      if (ch === '"' && src[i + 1] === '"') {
        field += '"';
        i++;
      } else if (ch === '"') {
        inQuotes = false;
      } else {
        field += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ",") {
      row.push(field);
      field = "";
    } else if (ch === "\n" || ch === "\r") {
      if (ch === "\r" && src[i + 1] === "\n") i++;
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
    } else {
      field += ch;
    }
  }
  if (field !== "" || row.length) {
    row.push(field);
    rows.push(row);
  }
  const [header, ...body] = rows.filter((r) => r.some((c) => c.trim() !== ""));
  if (!header) return [];
  return body.map((r) => Object.fromEntries(header.map((h, i) => [h.trim(), (r[i] ?? "").trim()])));
}

function toCompound(r: Record<string, string>): Compound {
  const id = r.mavat_plan_id || encodeURIComponent(`${r.city}-${r.name_he}`);
  return {
    id,
    city: r.city,
    name: r.name_he,
    initiator: r.initiator_he,
    declared: r.declared === "true",
    existingUnits: Number(r.existing_units) || 0,
    proposedUnits: Number(r.proposed_units) || 0,
    planNumber: r.plan_number,
    executionStarted: r.execution_started === "true",
    permitsTotal: r.permits_total ? Number(r.permits_total) : null,
    mavatUrl: r.mavat_url || null,
    sourceUrl: r.source_url,
    fetchedAt: r.fetched_at,
  };
}

let cache: Compound[] | null = null;

export function getCompounds(): Compound[] {
  if (cache) return cache;
  const files = fs
    .readdirSync(SEED_DIR)
    .filter((f) => f.startsWith("compounds_") && f.endsWith(".csv"))
    .sort();
  cache = files
    .flatMap((f) => parseCsv(fs.readFileSync(path.join(SEED_DIR, f), "utf-8")))
    .map(toCompound)
    .sort((a, b) => a.city.localeCompare(b.city, "he") || a.name.localeCompare(b.name, "he"));
  return cache;
}

export function getCompound(id: string): Compound | undefined {
  return getCompounds().find((c) => c.id === id);
}

export function summarize(list: Compound[]) {
  return {
    compounds: list.length,
    declared: list.filter((c) => c.declared).length,
    cities: new Set(list.map((c) => c.city)).size,
    existingUnits: list.reduce((s, c) => s + c.existingUnits, 0),
    proposedUnits: list.reduce((s, c) => s + c.proposedUnits, 0),
  };
}
