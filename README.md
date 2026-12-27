# Mini Clinical Data Platform

Turns four synthetic patient CSV files into one clean, private dataset with a safe count API.
Work in progress: ingestion and normalization are done. Privacy, the research answer and the API come next.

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
The run writes `rejects.csv` (file, row number, rule, reason) and `report.json` (rows per rule).

Data source: Coherent Data Set, MITRE, CC BY 4.0. The data is not included in this repository.
