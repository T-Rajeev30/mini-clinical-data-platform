# Mini Clinical Data Platform

Turns four synthetic patient CSV files into one clean, private dataset, and answers questions about it
with counts that are safe to share. Python, DuckDB and FastAPI. No AI models or API keys at run time.

**[Watch the 38-second demo](https://cdn.jsdelivr.net/gh/T-Rajeev30/mini-clinical-data-platform@6abc1d8/video/demo.mp4)**

**[Try the live demo](https://mini-clinical-data-platform-iota.vercel.app)**: the real pipeline, auditor and website, on
1,500 made-up patients. The hackathon data is not uploaded, so its answers differ from ours.

## Architecture

Two halves share one folder. The **pipeline** runs once, and turns raw files into a private dataset. The **question
side** reads that dataset, and every patient count it gives out must first pass the **auditor**.

```mermaid
flowchart TB
    CSV["Raw CSV files<br/>patients, conditions, medications, observations"]

    subgraph MEM["1. PIPELINE: raw data stays in memory"]
        L["<b>Load</b> · ingest.py"] --> C["<b>Clean</b> · normalize.py, drugs.py"]
        C --> P["<b>Protect</b> · privacy.py"]
        P --> K["<b>Self-check</b> · privacy.py, pipeline.py"]
        SECRET["Secret key, git-ignored"] -.-> P
    end

    subgraph DISK["2. OUTPUT FOLDER: no names or real patient IDs"]
        DB[("<b>clinical.duckdb</b><br/>clean, private data")]
        REP[("<b>rejects.csv, report.json</b><br/>what was rejected and why")]
    end

    subgraph ASK["3. QUESTIONS: only counts come out"]
        WEB["<b>Website and API</b><br/>React, api.py"] --> Q["<b>Find matching patients</b> · SQL"]
        CLI["<b>Command line</b><br/>answer"] --> Q
        Q --> A{"<b>Auditor</b><br/>audit.py"}
        A <-.-> HIST[("<b>audit.sqlite</b><br/>every past answer")]
    end

    CSV --> L
    K --> DB
    K --> REP
    DB --> Q
    A -->|safe| YES["A count"]
    A -->|risky| NO["Refused"]

    classDef gate fill:#ffc83d,stroke:#33234f,color:#231a35
    classDef store fill:#e9e2f8,stroke:#5a3ea6,color:#231a35
    classDef no fill:#f8d7da,stroke:#b8152f,color:#231a35
    class A,YES gate
    class REP,DB,HIST store
    class NO no
```

### What the pipeline does
| Step | What happens | Code |
|---|---|---|
| 1. Load | Reads every value as text, so a bad value reaches our rules instead of crashing the loader | `ingest.py` |
| 2. Clean | Puts dates, units and drug names into one form. Rejects bad rows with a reason. Rows in must equal rows kept plus rows rejected | `normalize.py`, `drugs.py` |
| 3. Protect | Replaces patient IDs with keyed hashes, works out ages, then moves each patient's dates by one secret shift. Names, addresses and other IDs are never copied | `privacy.py` |
| 4. Self-check | Looks for leftover identifiers, and checks that shifting dates did not change the research answer | `privacy.py`, `pipeline.py` |
| 5. Save | Writes the dataset and the quality report. The old database is replaced only once the new one is complete | `pipeline.py`, `report.py` |

### What happens to a question
```mermaid
flowchart LR
    Q["Question"] --> V{"Valid<br/>input?"}
    V -->|no| E["Error 422"]
    V -->|yes| S["Find matching<br/>patients"]
    S --> C1{"At least<br/>10 people?"}
    C1 -->|yes| C0{"Same group<br/>answered before?"}
    C0 -->|yes| OK["Show the count"]
    C0 -->|no| C2{"Differs from an<br/>earlier answer by<br/>1 to 9 people?"}
    C2 -->|no| C3{"Can any mix of<br/>answers isolate<br/>1 to 9 people?"}
    C3 -->|no| M["Remember it"] --> OK
    C1 -->|no| R["Refused"]
    C2 -->|yes| R
    C3 -->|yes| R

    classDef ok fill:#ffc83d,stroke:#33234f,color:#231a35
    classDef no fill:#f8d7da,stroke:#b8152f,color:#231a35
    class OK ok
    class R,E no
```
The last check is what makes this platform different: four counts that each look harmless can still be added and
subtracted to single people out. Every refusal has the same message, so it does not say which check failed.

### Why it is built this way
| Choice | Reason |
|---|---|
| DuckDB | Handles about 1.9 million rows on a laptop with plain SQL, and needs no server |
| Raw data only in memory | Nothing raw is left on disk, even in temporary files |
| SQLite for the auditor's history | Survives restarts, and locks so two questions at once cannot slip past each other |
| One auditor for the website, API and command line | No way of asking skips the privacy checks |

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
`GET /attacks` and `GET /practice` (the puzzle, made-up people only). Interactive docs are at `/docs`. There is no login, so `serve` listens on this computer only.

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
| `api/index.py`, `deploy/people.py` | the live demo on Vercel, and its made-up patients |
| `clinical/demo.py` | the made-up people in the practice puzzle |

See [WRITEUP.md](WRITEUP.md) for design and limits, [DEMO.md](DEMO.md) for a walkthrough, and
[AI_LOG.md](AI_LOG.md) for how AI was used.

Data source: Coherent Data Set, MITRE, CC BY 4.0.
