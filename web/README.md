# Web app (Next.js): investor demo

Hebrew, right-to-left. Lists urban-renewal compounds nationwide from the seed files in `../db/seed/`.
Every `compounds_<city>.csv` file there is loaded, so adding a city = adding a CSV with the same columns
(see `db/seed/compounds_kfar_saba.csv`).

```bash
cd web
npm install
npm run dev        # http://localhost:3000
npm run build      # production build (pre-renders every compound page)
```

Pages: `/` (search by city, compound or plan number; filter by city and "declared only") and
`/compounds/<id>` (one compound, with a link to its plan in Mavat and the data source).
