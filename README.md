# Mini Clinical Data Platform

Turns four synthetic patient CSV files into one clean, private dataset with a safe count API.
Work in progress: ingestion, normalization, privacy and date shifting are done. The research answer and the API come next.

## Setup (Python 3.10+)
```
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
```

## Run
```
python -m clinical run --data <folder> --out <folder>
python -m pytest
```
`<folder>` must hold `patients.csv`, `conditions.csv`, `medications.csv` and `observations.csv`.
The run writes three files to the output folder:
- `clinical.duckdb`: the clean dataset, with made-up patient IDs and shifted dates
- `rejects.csv`: file, row number, rule and reason for every rejected row
- `report.json`: rows affected by each rule

## Secret
Patient IDs and date shifts come from a secret. Set `CLINICAL_SECRET` (at least 32 characters), or let the
first run create `.clinical.secret`, which git ignores. Keep it private and keep it safe: anyone with the
secret and a real patient ID can find that patient, and a different secret gives different made-up IDs.

Data source: Coherent Data Set, MITRE, CC BY 4.0. The data is not included in this repository.
