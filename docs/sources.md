# Data sources: what we checked

Phase 0 findings. Last checked: **2026-11-30**, from a cloud server (US IP) with a descriptive
User-Agent, at most one request every 2–3 seconds per host. Update this file whenever something is confirmed.

> The product is now nationwide (see `CLAUDE.md`). National sources come first; the Kfar Saba findings
> below are kept for the later municipal-protocols layer.

## National sources (Phase 0b)

### Checked on 2026-11-30

Ido confirmed from home (Israel) that nadlan.gov.il, the Urban Renewal Authority page on gov.il (including a list of
declared compounds) and GovMap all open in a browser.

**Urban Renewal Authority compound list (gov.il)**: checked by Ido in a browser, from Israel
- URL: https://www.gov.il/apps/moch/viewlist/renew/mitchamim-rashut (reached from `gov.il/he/pages/mitchamim`).
- A table of urban-renewal compounds **nationwide**, declared and not declared, with a filter by locality.
  Columns: שם המתחם, יוזם התכנית, מצב הכרזה (מוכרז / לא מוכרז), יח"ד קיים, יח"ד מוצע, מספר תכנית, מצב ביצוע,
  סה"כ היתרים, and a link to the plan in Mavat (`https://mavat.iplan.gov.il/SV4/1/<plan id>/310`).
- **No download file** (no Excel/PDF). The table loads in parts. The only links go to Mavat and to maps.
- Kfar Saba: 12 compounds, 9 declared, 2,410 existing → 8,909 proposed units. Saved as seed data in
  `db/seed/compounds_kfar_saba.csv` (copied by hand from the table on 2026-11-30).
- Kfar Saba plan numbers in the list mostly look like `405-XXXXXXX` (the local committee's prefix), plus
  `כס/22/5/ג` and `תמל/2040`. The Mavat link carries Mavat's internal plan id.
- "מוכרז" means declared as a פינוי-בינוי compound under section 14 of the Government Authority for Urban Renewal Law, 2016.
- **gov.il terms of use** (`https://www.gov.il/he/pages/gov_terms_of_use`, updated 17.11.2026; read from a copy Ido saved):
  - Misuse clause: "אין לנסות לגשת אליהם [לשירותים] בכל דרך אחרת מלבד דרך הממשק וההוראות המסופקות באתר".
    A script that pulls the list from the app's data calls is not "the interface provided", so **no automated collection
    of this list without permission**.
  - Copyright in government publications belongs to the State. Fair use, including reasonable quotation with the source,
    is allowed. Copying, publishing or making protected material available to the public needs prior written consent.
    (Plain facts, like a compound's name or unit count, are generally not protected by copyright, but whether our use is
    fine is a legal question. Get permission or advice before launch.)
  - **Decision:** the hand-copied Kfar Saba rows are fine for development. For the nationwide list, ask the Urban Renewal
    Authority for the data as a file with permission to use it, or file a Freedom of Information request (חוק חופש המידע).
- **Request sent 2026-12-02:** Ido emailed the authority at `Renew@moch.gov.il` (address confirmed by Ido on gov.il)
  asking for the nationwide list as a file and permission to show it. If there is no answer by 2027-01-02, file a
  Freedom of Information request (text ready in the "בקשות לנתונים" doc).

**Tax Authority / Survey of Israel real-estate site (`www.nadlan.gov.il`)**
- Answers our cloud server too (HTTP 200, served from Amazon S3). `robots.txt`: `Allow: /`, `Crawl-delay: 5`.
- How the site loads data (read from its public `config.json` and JavaScript):
  - deals: static JSON files `https://data.nadlan.gov.il/api/deals/{settlement|neighborhood|street|asset}/{id}_{page}.json`
  - rents: `https://data.nadlan.gov.il/api/rents/...`, area pages: `https://data.nadlan.gov.il/api/pages/...`
  - index files: `https://data.nadlan.gov.il/api/index/` (`PolyNeighSett.json`, `neigh.json`, `dealNatureIndex.json`)
  - the deal files need no token; reCAPTCHA Enterprise protects other actions (land-registry extract orders, contact form).
  - `data.nadlan.gov.il` has no `robots.txt` (S3 "Access Denied").
- **Terms of use (תנאי שימוש, in the site's code, `?view=termsofprivacy`) forbid what we need, unless the Survey of Israel
  (המרכז למיפוי ישראל, מפ"י) approves in writing in advance:**
  - "אין לעשות כל שימוש מסחרי ו/או שאינו אישי או פרטי במידע … ללא קבלת אישורו של המרכז … מראש ובכתב". Approval may be
    conditioned on terms, including payment. Even adding a link to the site for commercial purposes needs approval.
  - Scraping, bots, automated collection, "using APIs without explicit permission", and machine learning on the data are forbidden.
  - Downloads are allowed for personal, non-commercial use only. Downloading many maps/data/layers for analysis or
    commercial use needs prior written approval.
- **Decision:** we do **not** collect deal data from nadlan.gov.il until we have written approval from מפ"י.
- **Request sent 2026-12-02:** Ido emailed a request for commercial-use approval (deals, rents, GovMap address lookup)
  to `nadlan@mapi.gov.il`, the address the site itself gives in its privacy text. The site's contact form is under
  "יצירת קשר" in its menu. Waiting for a reply.
  No deal files were downloaded during this check (only `robots.txt`, the home page, `config.json` and the JavaScript bundle).

**GovMap (`www.govmap.gov.il`)**
- Home page answers our cloud server (200). No `robots.txt` (S3 "Access Denied"). Also run by the Survey of Israel,
  so expect terms like nadlan's. GovMap offers an official JavaScript API (`govmap.api.js`) that uses an access token.
  To check: its terms and how to get a token legitimately.

**Planning Administration GIS (`ags.iplan.gov.il`)**
- XPLAN web app at `/xplan/`. A page "שירותי מפה תכנוניים מקוונים" (`/services/?f=PlanningPublic`) lists online planning map
  services, marked "© כל הזכויות שמורות למינהל התכנון". It links to a gov.il guide on geographic data packages
  (`gov.il/he/Departments/Guides/geogeographic_packaging`), probably the official way to get plan data. gov.il blocks
  our cloud server, so that guide still needs reading from Israel.
- No `robots.txt` (the path returns an HTML error page).

### Still from web search only

What a web search turned up. Not yet checked against the real site.

| Source | What we know so far | To check |
|---|---|---|
| Urban Renewal Authority (gov.il) | Declares compounds in batches (e.g. 10, 13, 17, 25 at a time), on two tracks: "tax track" (developer-led) and "authorities track". Since a 2021 amendment, the authority's director-general signs declarations. It publishes an annual urban-renewal report. | Is there a list or file of all declared compounds? gov.il blocks our cloud server, so check from Israel. |
| Tax Authority real-estate database (`nadlan.gov.il`, gov.il service "real_estate_information") | The official source of sale prices. Unofficial tools say the site serves a JSON layer to browsers and answers **Israeli IPs only**. The State Comptroller says the transactions file is incomplete. | Terms of use, an official API or bulk download, and whether data.gov.il has the same data. |
| GovMap (`govmap.gov.il`) | Unofficial tools use a GovMap real-estate API without keys. | Terms of use, an official API, and the address ↔ gush/helka lookup. |
| XPLAN / iplan | XPLAN shows all plans submitted to planning institutions nationwide and is open to the public. | Whether the public GIS services (`ags.iplan.gov.il`) give plan status without a captcha. |
| data.gov.il | No urban-renewal or transactions dataset found by search. | Search the site from Israel. |

Third-party scraping services (for example on Apify) exist for these sites. **We do not use them**: they are
unofficial, may break the sites' terms, and some are built to get around blocks.

## Summary

| Source | Reachable by a script? | Listing / index | Format | robots.txt | Status |
|---|---|---|---|---|---|
| Kfar Saba municipality (`kfar-saba.muni.il`) | **No.** Cloudflare bot challenge on every URL, files included | Not found yet (site blocked) | PDF (council), DOCX (most committees) | Could not read (challenged) | Blocked from cloud; untested from a home connection in Israel |
| Mavat (`mavat.iplan.gov.il`) | Site yes, search **no** (captcha) | Internal JSON API, not public | PDF attachments | Disallows `*.pdf`, `*.gif`, `*.jpg`, `*.jpeg` | No usable open endpoint found |
| data.gov.il | **No.** HTTP 403 from CloudFront on every page except robots.txt | Unknown | Unknown | Allows `/`, disallows `/api/` | Blocked from this IP (probably geo or firewall) |
| Gov. Authority for Urban Renewal (`www.gov.il`) | **No.** Cloudflare "Attention Required" | Unknown | Unknown | `/robots.txt` returns the site's HTML, so no rules published | Blocked from this IP |

**Main finding:** from a cloud server, none of the four sources can be read by a script without
getting past a bot check or captcha, which the brief forbids. This matters for the plan to run the
scraper on GitHub Actions, which also runs on cloud servers. See "Open questions" below.

---

## 1. Kfar Saba municipality: `kfar-saba.muni.il`

**What happened:** every request, to both `www.kfar-saba.muni.il` and `kfar-saba.muni.il`, for the home page,
`/robots.txt` and the `/uploads/...` PDFs, returned **HTTP 403** with `cf-mitigated: challenge` and a
"Just a moment..." page. That is a Cloudflare managed challenge, which expects a real browser to run
JavaScript. We stopped there: solving or getting around it would break the "no bypassing" rule.

**Not yet known:** whether the challenge also appears for a normal connection from Israel. Cloudflare
decides partly by IP reputation (cloud servers score badly) and country. Test it by running
`python -m pipeline.spike.download` from a home computer.

**What we learned anyway (from a web search engine's index of the site):**

- Documents live at `/uploads/n/<unix-timestamp>.<4 digits>.pdf|docx`. **The number is the upload time.**
  Example: council meeting 12/24, held 2024-09-04, is `1728192582.1465.pdf`, uploaded 2024-10-06 (about a month
  after the meeting, presumably once the protocol was approved). The 4-digit suffix looks random, so
  URLs cannot be guessed. We need the index pages.
- Council protocols (`ישיבת מועצה מן המניין` / `שלא מן המניין`) are PDFs, numbered `N/YY` (e.g. 17/25, 1/26).
- Many committee protocols are **DOCX**: finance, road safety, environment, security, audit, anti-violence,
  drug prevention. The extractor supports DOCX for this reason.
- **No local planning committee (`ועדה מקומית`) protocols showed up** in the search results. They may be
  published on a separate Complot-based site, which matches the brief's note. The link has to come from the municipality site.
- The search snippets say a council protocol from 2026 discusses whether every committee protocol was
  published on the site. Publication may be incomplete.

**Index pages:** not found yet. To do in a browser: find and record the URLs of the pages that list
(1) council protocols, (2) local planning committee protocols, (3) planning subcommittee protocols,
(4) the Complot engineering-information site, if there is one.

**Candidate documents** (seen in the search index; the titles come from search snippets and are unverified; listed in
`tests/fixtures/protocols/manifest.csv`):

| URL | Uploaded | What the snippet said |
|---|---|---|
| https://kfar-saba.muni.il/uploads/n/1728192582.1465.pdf | 2024-10-06 | Council meeting 12/24, 2024-09-04 |
| https://www.kfar-saba.muni.il/uploads/n/1752125974.9704.pdf | 2025-07-10 | Council protocol, 2025 |
| https://kfar-saba.muni.il/uploads/n/1766989458.7602.pdf | 2025-12-29 | Council meeting 17/25 |
| https://www.kfar-saba.muni.il/uploads/n/1769334018.1760.pdf | 2026-01-25 | Council protocol |
| https://www.kfar-saba.muni.il/uploads/n/1771926934.1329.pdf | 2026-02-24 | Council protocol (1/26 or 2/26?) |
| https://www.kfar-saba.muni.il/uploads/n/1670152052.8843.pdf | 2022-12-04 | Planning-institution hearing on a master plan, 2022-11-30 |

## 2. Mavat / Tichnun Zamin: `mavat.iplan.gov.il`

- The site is an Angular single-page app. `robots.txt` allows everything except files ending in
  `.pdf`, `.gif`, `.jpg`, `.jpeg`.
- The app talks to an **internal JSON API** at `https://mavat.iplan.gov.il/rest/api`. Routes seen in its code:
  `sv3/Search` (plans, meetings), `sv7/SearchCommittee`, `SV4/<entity>?pln=|mid=|pid=&guid=` (details),
  `Attacments` (documents), `Luts/<n>` (lookup tables). It is not documented as a public API.
- `POST sv3/Search` answers **401 `{"CaptchaNotValid": true}`**, so search is captcha-protected. Not automating it.
- `SV4/1?pln=<plan number>&guid=0` answers 200 with an **empty body**, even for a real-looking Kfar Saba
  plan number (416-0709253). It probably needs the token the captcha flow produces.
- **Conclusion:** no open endpoint usable within the rules. Next things to check:
  - iplan's public map services (ArcGIS REST at `ags.iplan.gov.il`). That host is not yet on this environment's allowlist.
  - `apps.land.gov.il/IturTabotData/...`, which serves plan regulations and deposit notices as PDFs for the Merkaz district
    (search results show IDs like `4053179`). Not checked yet.
  - Or treat Mavat as a manual lookup when the admin page needs a plan's status.

## 3. data.gov.il

- `robots.txt`: `Allow: /`, `Disallow: /api/`, so the CKAN API is off-limits to crawlers by robots.txt, even
  though it is the normal developer interface. Dataset pages and resource downloads (`/dataset/...`) are allowed.
- Every other request (including `/dataset?q=...`) got **HTTP 403 "Request blocked" from CloudFront**. This is likely
  a country or cloud-IP firewall rule. Untested from Israel.
- No dataset of declared urban-renewal compounds confirmed yet (a web search found none).

## 4. Government Authority for Urban Renewal (`www.gov.il`)

- `www.gov.il` pages return **403 Cloudflare "Attention Required"** to this server. `/robots.txt` returns the site's HTML
  page, not a robots file.
- The authority does publish declarations of compounds (the news covers them). Whether there is a downloadable
  list for Kfar Saba is unverified.

## Not a data source, but useful

- **nadlancenter.co.il** (real-estate news) already reports Kfar Saba renewal decisions, for example: Kisufim / Gabai
  (about 480 units, approved for deposit), Bonei HaTichon on Ramez St (233 units), Sokolov (134 units), Y.N.V.B and Best
  (151 units), Sheshet HaYamim (386 units, at the local committee). Good for a seed list of compound names and for
  checking our output, but it is copyrighted news: do not scrape it.

## Open questions for Ido

1. **Does the municipality site load normally from your home connection, and does the download script get through?**
   If not, the scraper cannot run unattended anywhere without breaking the rules. Options: ask the municipality
   for access (an allowlist for our bot, an RSS feed or an email list of new protocols), or run it semi-manually.
2. **GitHub Actions** runs on cloud IPs, like this session. Expect the same block there.
3. **data.gov.il's API** is under `/api/`, which robots.txt disallows. Is that acceptable (it is their official API),
   or do we stay with file downloads only?
