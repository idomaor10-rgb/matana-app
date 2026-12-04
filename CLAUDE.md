@AGENTS.md

# CLAUDE.md — real-estate investor app (working name: "Pinui Tracker")

> Project brief for Claude Code. Read this fully before writing code.
> Owner: Ido (solo developer, Next.js + Python + Claude API). UI language: **Hebrew (RTL)**.
> Code, comments, commits: **English**.

Phase status and findings: see `docs/sources.md` and `pipeline/README.md`.

> **Direction change (2026-11-30):** the product is now **nationwide** and aimed at **real-estate investors**.
> Data comes from **national sources first**. Municipal protocols (the original Kfar Saba plan) become a
> later layer, added city by city. The Kfar Saba extraction spike stays useful for that layer.

---

## 1. What we're building

A website/app that gives **Israeli real-estate investors** what they need to know about an area or a property,
in one place, with every fact linked to its public source:

- **Where urban renewal is happening** (פינוי-בינוי / התחדשות עירונית): declared compounds and the status of their plans, anywhere in Israel.
- **My properties:** an investor adds a property they own or are considering. We show:
  - a **value estimate** based on real recent transactions nearby (always with the transactions it came from),
  - whether it sits in or near a renewal compound, and that compound's stage,
  - what is planned around it.
- **Alerts** when something changes: a compound is declared, a plan is deposited or approved, new transactions nearby.

**The product, in one line:** *"Everything an investor needs to know about a property or an area, from public data, with sources."*

### Target users (in priority order)

1. **Real-estate investors** (small and mid-size) who buy older apartments, especially in renewal areas. **Primary paying customer.**
2. **Real-estate brokers (מתווכים)** who want an information edge.
3. **Owners/residents** in renewal compounds. Free tier, and our growth channel.

### Scope

- **Nationwide**, built on national data sources that cover every city in the same format.
- MVP features (in order): compound map + search → plan status → "my properties" with value estimate → alerts.
- Municipal committee protocols come **after** the MVP, one city at a time (Kfar Saba first). Many municipalities
  use the same website platform (`/uploads/n/...` URLs seen on Kfar Saba and Rehovot), so one scraper may cover several cities.
- "All the investor's needs" is the long-term vision. Build in the order above; park new ideas in Phase 5 until the MVP works.

---

## 2. Data sources (verify each one before building on it)

| Source | What it gives us | Notes / status |
|---|---|---|
| Government Authority for Urban Renewal (הרשות הממשלתית להתחדשות עירונית, gov.il) | Compounds nationwide (declared or not): name, initiator, units existing/proposed, plan number, execution status, permits, Mavat link | List at `gov.il/apps/moch/viewlist/renew/mitchamim-rashut`. No download file. gov.il blocks our cloud server (Cloudflare), and its terms forbid accessing services other than through the site's interface: **no automated collection; ask the authority for the data**. Kfar Saba seed (copied by hand): `db/seed/compounds_kfar_saba.csv`. |
| Planning Administration: XPLAN, Mavat (`mavat.iplan.gov.il`), iplan GIS services | Plans nationwide: number, name, area, status (submitted / deposited / approved), documents | Mavat search needs a captcha (off-limits). Check XPLAN and the public GIS services (`ags.iplan.gov.il`) for an open endpoint. |
| Tax Authority / Survey of Israel real-estate site (`nadlan.gov.il`) | Actual transactions: date, address, gush/helka, price, area, rooms, floor; also rents | Basis for value estimates. Data is reachable (static JSON, also from the cloud), **but the terms of use forbid commercial use, scraping and API use without prior written approval from the Survey of Israel (מפ"י)**. Do not collect it until approval is in hand. See `docs/sources.md`. |
| GovMap (`govmap.gov.il`) | Address ↔ gush/helka lookup, map layers, transactions layer | Needed to locate a user's property. Also run by the Survey of Israel: expect the same terms. Has an official JS API with tokens; check its terms. |
| data.gov.il | Open datasets (addresses, planning, maybe transactions) | Blocked from our cloud server (CloudFront 403). `robots.txt` disallows `/api/`. |
| Official Gazette (ילקוט הפרסומים) | Legal notices of plan deposit and approval, nationwide | Possible reliable status signal. Not checked yet. |
| Municipal protocols (council, local planning committee) | Early signals before plans reach national systems | **Later layer.** Kfar Saba spike done: see `docs/sources.md`. |

**Phase 0b must confirm, for each national source:** how data is accessed (official API, file download, or web page),
the update frequency, the format, whether it works from Israel and from a cloud server, and the robots.txt / terms-of-use limits.

### Scraping rules (non-negotiable)

- Respect `robots.txt` and each site's terms of use. Prefer official APIs and downloadable files over scraping.
- Rate-limit to **≤1 request every 2–3 seconds** per host and use a descriptive User-Agent.
- Cache every downloaded file and never re-download unchanged files (ETag/Last-Modified or a content hash).
- Public data only. **No logins, no captcha solving, no bypassing bot protection, no third-party scraper services.**
- Store the **source URL and the fetch date** on every fact. Every alert and every number shown links back to its source.

---

## 3. Known hard problems ⚠️

1. **Permission to use the data.** Being able to reach a site is not permission. The transactions data (nadlan.gov.il,
   GovMap) needs written approval from the Survey of Israel for commercial use. Check each source's terms of use before
   building on it, and record them in `docs/sources.md`. Approvals and any fees go through Ido's parents (Ido is under 18).
2. **Access from abroad.** Some Israeli government sites (gov.il, data.gov.il) block our cloud server (US IP); nadlan.gov.il
   and GovMap do not. The data pipeline may have to run from a machine in Israel.
3. **Hebrew PDF text extraction** (for protocols and plan documents). Text often comes out reversed, with broken
   word order or merged columns. Already handled in `pipeline/extract/` (two engines, orientation scoring, Tesseract OCR
   fallback, `extraction_method` logged). Keep the extraction-quality test with real documents in `tests/fixtures/`.
4. **Matching** a user's address, a transaction, a plan and a compound to each other. Strongest signal first:
   gush/helka → plan number → address/street → compound name.
5. **Value estimates** are only as good as the transactions behind them (the State Comptroller notes the transaction
   file is incomplete). Always show the range, the number of deals, and the deals themselves.

---

## 4. Architecture

```
┌──────────────┐   ┌───────────────┐   ┌────────────────┐   ┌──────────────┐
│ Collectors   │ → │ Normalize +   │ → │ AI parsing     │ → │ Matching,    │
│ (national    │   │ extract text  │   │ (Claude API →  │   │ estimates,   │
│  sources)    │   │ (PDF → text)  │   │  JSON events)  │   │ alerts       │
└──────────────┘   └───────────────┘   └────────────────┘   └──────────────┘
                                │
                       ┌────────▼────────┐
                       │ Postgres        │ ← Next.js web app (Hebrew RTL, map)
                       │ (Supabase)      │
                       └─────────────────┘
```

### Stack

- **Web:** Next.js (App Router) + TypeScript + Tailwind, `dir="rtl"` and `lang="he"` at the root. Hebrew font: Heebo or Assistant.
  A map view (library to be chosen; prefer free/open tiles). Mobile-first: investors check on the go. A native app only later.
- **Pipeline:** Python 3.12 (`/pipeline`). Plain scripts with a simple job runner. No Airflow or other heavy orchestration.
- **DB + auth:** Supabase (Postgres + Auth). Row-level security on everything user-owned (`user_properties`, `subscriptions`).
  Consider PostGIS for "near this address" queries.
- **AI:** Anthropic API.
  - `claude-haiku-5-5` for bulk extraction and classification (cheap).
  - `claude-sonnet-5-5` for user-facing Hebrew summaries and hard documents.
  - Always request **structured JSON output** and validate it with Pydantic. Retry once on invalid JSON.
- **Scheduling:** GitHub Actions cron (daily) to start, **if** the sources answer from it. Otherwise a small machine in Israel.
- **Email:** Resend. WhatsApp alerts later.

### Repo layout

```
/web            Next.js investor app (demo running on seed data; see web/README.md)
/pipeline
  /common       polite fetching, shared helpers
  /sources      one module per data source (urban_renewal_authority.py, iplan.py, nadlan.py, kfar_saba_muni.py, ...)
  /extract      pdf → text, OCR fallback, quality scoring
  /parse        Claude prompts + Pydantic schemas
  /match        link transactions, plans, compounds and user properties
  /estimate     value estimates from comparable transactions
  /alerts       build + send notifications
/db             SQL migrations (Supabase)
/tests          fixtures (real documents + expected output)
```

The repo root also holds an older, separate Next.js app (a gift finder, "מתנה מושלמת", `app/`). Leave it alone unless Ido says otherwise.

---

## 5. Data model (initial)

- **compounds** — a renewal compound (מתחם)
  `id, city, name_he, aliases[], declared_at, track (tax | authorities | other), existing_units, planned_units, plan_numbers[], gush_helka[], geometry, status (enum), status_updated_at, source_url`
- **plans** — a plan from the Planning Administration
  `id, plan_number, name_he, city, status (enum), status_date, gush_helka[], geometry, source_url, fetched_at`
- **transactions** — a real sale
  `id, deal_date, city, address, gush, helka, sub_helka, price, area_sqm, rooms, floor, build_year, source, source_url, fetched_at`
- **user_properties** — a property an investor follows
  `id, user_id, address, city, gush, helka, sub_helka, area_sqm, rooms, floor, purchase_price, purchase_date, created_at`
- **estimates** — a value estimate for a user property
  `id, user_property_id, low, mid, high, price_per_sqm, comparable_count, comparable_ids[], method_version, created_at`
- **documents** — every fetched file
  `id, source, url, title, doc_type, meeting_date, fetched_at, content_hash, extraction_method, raw_text`
- **events** — a structured fact about a compound or plan
  `id, document_id, compound_id (nullable until matched), plan_id (nullable), event_type, summary_he, quote_he, confidence, page_number, created_at`
- **event_type enum:**
  `declaration_approved` (הכרזה על מתחם), `plan_submitted`, `discussed_in_committee`, `approved_for_deposit` (הפקדה),
  `objections_hearing` (דיון בהתנגדויות), `plan_approved` (אישור/מתן תוקף), `permit_related`, `developer_selected`, `other`
- **subscriptions** — `user_id, target_type (compound | plan | area | user_property), target_id, channel (email), created_at`
- **alerts_sent** — `subscription_id, event_id, sent_at` (to avoid duplicates)

Design for nationwide from day one: every row has a `city`, and nothing assumes one city.
Events with confidence below a threshold go into a **manual review queue** (a simple admin page) and are not sent to users.

---

## 6. AI parsing: prompt contract

Used for documents (protocols, plan documents, gazette notices), after splitting them into chunks by item (סעיף) where possible:

- **Input:** the cleaned Hebrew text of one item, plus the document metadata.
- **Output:** JSON matching the Pydantic `ExtractionResponse` (`pipeline/parse/schemas.py`): a list of `ExtractedEvent`
  with `event_type, compound_name_he, streets, plan_numbers, gush_helka, decision_he, quote_he (≤ 25 words), confidence`.
- Rules for the model: **extract only what the text states**. No guessing. Empty list if the item isn't about urban renewal. Hebrew output.
- Prompts live in `/pipeline/parse/prompts/` as versioned files. Log the prompt version on each event.
- Track token usage per run and print a cost estimate after each pipeline run.

---

## 7. Build phases

### Phase 0 — Kfar Saba spike ✅ (done, partly blocked)

- [x] Extraction (PDF/DOCX, reversed-text fix, OCR fallback) and Claude parsing code, with tests.
- [x] Source check: the municipality site blocks automated access from our cloud server. See `docs/sources.md`.
- [ ] Run on 10 real protocols and 3 Claude runs — waiting for files downloaded by hand. Moves to Phase 4.

### Phase 0b — National sources spike (do this next)

- [ ] For each national source in section 2: confirm access method, format, update frequency, terms, and whether it answers from Israel / from the cloud.
- [ ] Get the list of declared compounds (at least one city's worth) and plan statuses for them.
- [ ] Get 50–100 real transactions around one compound and try a first value estimate.
- [ ] Decide where the pipeline runs (cloud vs. a machine in Israel).
- [ ] **Stop and report findings to Ido before Phase 1.**

### Phase 1 — Data MVP

- [ ] Supabase schema and migrations.
- [ ] Collectors for: declared compounds, plan status, transactions (incremental, cached).
- [ ] Matching compounds ↔ plans ↔ gush/helka.
- [ ] First value-estimate method (comparable transactions) with tests.

### Phase 2 — Web app MVP

- [x] Demo in `/web`: nationwide compound search (by city, name, plan number), compound pages, disclaimer. Seed data: Kfar Saba only.
- [ ] Hebrew RTL landing page: what it does, plus email sign-up.
- [ ] Map + search of renewal compounds by city, street or compound name, with a status badge.
- [ ] Compound page: status timeline, each step linked to its source.
- [ ] "My properties": add an address → value range with the deals behind it, nearby compounds and plans.
- [ ] "Follow" with email alerts.
- [ ] Simple admin page: review queue, approve or reject events, edit compound aliases.

### Phase 3 — Monetization (only after real users)

- Free: follow 1 property or compound, weekly digest.
- Paid (investors/brokers): unlimited properties, instant alerts, CSV export, area reports, a "new this week" digest.
- Payments: **not now.** Ido is under 18, so payments and business registration must go through his parents.
  Do not integrate a payment provider without asking.

### Phase 4 — Municipal protocols layer

- [ ] Kfar Saba first (spike code is ready), then other cities, prioritizing cities with the most compounds and shared website platforms.
- [ ] Early alerts from local committee decisions before they reach national systems.

### Phase 5 — Later ideas (do not build yet)

- Rental prices and yield, mortgage and cash-flow calculators.
- TAMA 38 and other renewal types, building permits.
- Neighborhood context: transport plans, schools, new construction.
- WhatsApp alerts, a native mobile app.
- "Ask about a property or area" chat over our data.

---

## 8. Product & legal guardrails

- Show this disclaimer on every page: **"המידע מבוסס על מסמכים ציבוריים ואינו מהווה ייעוץ משפטי או השקעות. יש לבדוק מול המקור."**
  ("The information is based on public documents and is not legal or investment advice. Check against the source.")
- **Value estimates are not appraisals.** Appraisal (שמאות מקרקעין) is a licensed profession in Israel. Never call our number
  a שומה or "the value"; call it an estimate based on nearby transactions, show the range, the number of deals and the deals
  themselves, and add: "אינה מהווה שומת מקרקעין".
- Every event and every number shows its **source link and date** (and page, for documents).
- No personal data about private people from public documents: ignore names of objectors, owners and residents. Do not store them.
- User properties are private to their owner (row-level security). Store only what's needed. Raw text stays server-side.

---

## 9. Working conventions for Claude Code

- **Ask before** big architectural changes, adding paid services, or anything that costs money.
- Small commits with clear messages, one feature per branch.
- Write tests for extraction, parsing schemas, matching, and value estimates.
- Secrets go in `.env.local` / `.env` (never committed). Keep `.env.example` up to date.
- When something about a data source is uncertain, **check the real site, write down what you found** in
  `docs/sources.md`, and don't assume.
- Ido learns best step by step. When you finish a phase, give a short explanation of what was built and why,
  plus how to run it. Talk to Ido in Hebrew.

---

## 10. Next command to run

Start **Phase 0b**. Check each national source in section 2, write the findings in `docs/sources.md`, and get a first
sample of compounds, plan statuses and transactions. Stop and report before Phase 1.
