# AI log

I used an AI coding assistant. This file records what it did, what it got wrong, and what I decided.

## Stage 1: inspect and plan (27 Dec 2026)
- **AI did:** read the brief, profiled the four CSV files, searched papers, GitHub issues and Hacker News, and measured differencing attacks against a plain "refuse counts under 10" rule on the hackathon data.
- **AI got wrong:** it first said "most" of the 14,574 rows labelled "Protein [Mass/volume]" had a contradictory unit. A closer look showed exactly 12,773: they sit at 60-80 while labelled g/dL, and the rest sit at 6-8.5.
- **AI could not do:** search Reddit, which I had asked for. Reddit blocks its search tool.
- **I changed:** I rejected choosing the original feature from the AI's opinion and asked for an evaluation based on data. That is why the attack measurements exist.

## Stage 2: ingestion and normalization (27 Dec 2026)
- **AI did:** wrote the loader, cleaning rules, unit and drug-name tables, report and tests.
- **Checked:** raw row counts were recounted with Python's own CSV reader and match the pipeline for all four files.
- **AI got wrong:** its first header reader crashed if a file had a badly encoded character near the top. A new bad-input test caught it; such rows are now logged as malformed.

## Stage 3: privacy and date shifting (27 Dec 2026)
- **AI did:** wrote the pseudonyms, age calculation, date shifting, identifier check and tests, and scanned the real output for every ID, name, address and encounter ID in the input. It found none.
- **AI got wrong:** its first leak test searched the raw bytes of the database file. DuckDB compresses its files, so that test could have missed a leak. It now reads back every stored value.

## Stages 4 to 6: research answer, API, auditor and full tests (27 Dec 2026)
- **AI did:** wrote the research query, a separate check in plain Python, the API, the auditor, the attack command and the tests. The two research answers match on the hackathon data and on three generated folders.
- **I changed:** my first plan compared new queries with old ones in pairs. The AI measured four-query attacks that get past pair checks, and I accepted its proposal to check all past queries together.
- **AI got wrong:** its first live API check hung because it called `localhost` while the server listens on `127.0.0.1`. The docs use `127.0.0.1`.
- **Known limit we kept:** the auditor can miss some small groups that only appear by merging several partial results. The write-up says so.

## Stage 7: docs (27 Dec 2026)
- **AI did:** wrote the README, write-up and demo script. I record the demo video myself.
