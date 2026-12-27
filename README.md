# Mini Clinical Data Platform

Turns four synthetic patient CSV files into one clean, private dataset, and answers questions about it
with counts that are safe to share. Python, DuckDB and FastAPI. No AI models or API keys at run time.

## Setup (Python 3.10+)
```
git clone https://github.com/T-Rajeev30/mini-clinical-data-platform.git
cd mini-clinical-data-platform
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
```
Download the hackathon data and unzip it into `data/`. It is not included here, and git ignores it.

## Commands
```
python -m clinical run --data data/coherent-clinical-data-csv --out out   # full pipeline
python -m clinical answer --out out                                       # research question
python -m clinical serve --out out                                        # website and API on http://127.0.0.1:8000
python -m clinical attack --out out                                       # attack our own privacy rules
python -m pytest                                                          # tests, on made-up data
python tests/independent_check.py --data data/coherent-clinical-data-csv  # second opinion on the answer
```
Any folder with the same four files works. `run` writes:
- `clinical.duckdb`: the clean dataset, with made-up patient IDs and shifted dates
- `rejects.csv`: file, row number, rule and reason for every rejected row
- `report.json`: rows affected by each rule
- `audit.sqlite`: the patient set behind every answered query. Keep it: deleting it resets the auditor.

Keep the output folder private. Only counts from `answer` and the API are meant to be shared.

## Website
Run `serve`, then open http://127.0.0.1:8000. It has five pages: what we built, the research question,
patient counts, data quality and the attack test, which includes a practice puzzle on made-up people. Every count goes through the same auditor as the API. Press
"Take the tour" for a guided walk. Every patient is drawn as a dot, and an answer lights up that many at random: the
page is told the number, never who.

It is a small React app in `frontend/src/`. The built copy is in `clinical/web/`, so running it needs only Python, and
nothing is loaded from the internet. To change it (Node 22 or later):
```
cd frontend && npm install
npm run dev      # live preview; needs `serve` running too
npm run build    # updates clinical/web/
```
Running the pipeline stays on the command line; restart `serve` after a new run.

## Ask a different research question
Every part of the question is an option. Answers go through the same auditor, so some will be refused.
```
python -m clinical answer --out out --drug simvastatin --lab 2093-3 --value 200
python tests/independent_check.py --data <folder> --drug simvastatin --lab 2093-3 --value 200 --lab-unit mg/dL
```
Options: `--drug`, `--diagnosis`, `--lab`, `--operator`, `--value`, `--min-age`, `--within-days`.
Put `<` and `>` in quotes: `--operator '<'`.

## API
`POST /count` returns how many patients match **every** filter. Give at least one.
```
curl -X POST http://127.0.0.1:8000/count -H 'content-type: application/json' -d '{
  "diagnoses": ["44054006"],
  "drugs": ["metformin"],
  "labs": [{"code": "4548-4", "operator": ">", "value": 8}]
}'
```
| Filter | Meaning |
|---|---|
| `diagnoses` | SNOMED codes, any date |
| `drugs` | generic names; combination products count for each ingredient |
| `labs` | at least one result where value `>`, `>=`, `<` or `<=` the threshold, in the standard unit |

| Status | Body |
|---|---|
| 200 | `{"status": "ok", "count": ...}` |
| 403 | `{"status": "refused", "message": ...}`: the same message whatever the reason |
| 422 | `{"status": "invalid", "problems": [...]}` |

The website also uses `POST /research` (the research question, with the same options as `answer`), `GET /options`
(menu names, leaving out anything with fewer than 10 patients), `GET /report` (rows per cleaning rule),
`GET /attacks` and `GET /practice` (the puzzle, made-up people only). Interactive docs are at `/docs`. There is no login: it listens on this computer only.

## Secret
Patient IDs and date shifts come from a secret. Set `CLINICAL_SECRET` (at least 32 characters), or let the
first run create `.clinical.secret`, which git ignores. Anyone with the secret and a real patient ID can find
that patient. A different secret gives different made-up IDs.

## Where things are
| File | Job |
|---|---|
| `clinical/pipeline.py` | the steps in order; start here |
| `clinical/ingest.py` | load CSVs as text, log malformed rows |
| `clinical/normalize.py` | cleaning rules, one line each |
| `clinical/drugs.py`, `clinical/reference/` | generic names, units, conversion formulas |
| `clinical/privacy.py` | made-up IDs, ages, date shifting |
| `clinical/research.py` | the research question in SQL |
| `clinical/audit.py`, `clinical/attack.py` | the query auditor, and attacks on it |
| `clinical/api.py` | the count API |
| `frontend/src/` | the website, one file per page; built into `clinical/web/` |
| `clinical/demo.py` | the made-up people in the practice puzzle |

See [WRITEUP.md](WRITEUP.md) for design and limits, [DEMO.md](DEMO.md) for a walkthrough, and
[AI_LOG.md](AI_LOG.md) for how AI was used.

Data source: Coherent Data Set, MITRE, CC BY 4.0.
