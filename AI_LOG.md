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
