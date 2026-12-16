# Sync tools

Run by the scheduled "Mishmar league sync" task, twice a day:

1. `hapoel_sync.py OUT_DIR` reads the three padel houses from the Hapoel Tel Aviv workplace league site and writes `h1.json`, `h2.json`, `h3.json`, `meta.json`.
2. `med_sync.py DB_DIR OUT_JSON` computes each linked player's own record (the medical date; team results are public on the page) from an export of the league page's database.
3. `make_ics.py OUT_DIR REPO_DIR` regenerates the subscription calendars in this repository and prints which files changed. If `OUT_DIR/marks.json` exists (the league page's `official/marks` document), a game an admin marked cancelled or postponed gets that word in its title and no reminder, while the league site still shows it on the same date with no score.

4. `make_public.py DB_DIR OUT_JSON` writes `data.json` for the public page `index.html` (schedule, tables, scores and who won each match) from the exported `official`, `coord` and `score` collections. It never writes a player's name.

Only the `.ics` files, `data.json`, the public page and these tools live here; no personal data is ever written to this public repository.
