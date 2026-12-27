# Demo script (about 4 minutes)

Before recording: finish the README setup, then start from an empty output folder so the auditor has no history.
The examples use `out-demo`. If it exists from an earlier take, use a new name such as `out-demo2`.

**1. Run the pipeline (40 s)**
```
python -m clinical run --data data/coherent-clinical-data-csv --out out-demo
head -5 out-demo/rejects.csv
```
Say: every file adds up, rows in = kept + rejected. The reject log names a row and a rule, never a patient.

**2. Answer the research question twice (40 s)**
```
python -m clinical answer --out out-demo
python tests/independent_check.py --data data/coherent-clinical-data-csv
```
Say: the second script shares no code with the first and reads the raw files. The answers match. This dataset has
no metformin combination products, so both ways of counting agree. We recommend including combinations, because
those patients did start metformin.

Optional, if there is time: change the question and check it again.
```
python -m clinical answer --out out-demo --drug simvastatin --lab 2093-3 --value 200
python tests/independent_check.py --data data/coherent-clinical-data-csv --drug simvastatin --lab 2093-3 --value 200 --lab-unit mg/dL
```

**3. Break it with bad inputs (50 s)**
```
python -m pytest -v -k "bad_lab or impossible or unknown_patient or contradicts or not_converted"
```
Say: wrong unit, impossible date, unknown patient. Each is logged with a reason, and nothing crashes.

**4. Try to single someone out (70 s)**

Start the website: `python -m clinical serve --out out-demo`, then open http://127.0.0.1:8000.
The first page, **What we built**, walks through the five steps. Click through them quickly.

- On **Count patients**, count Diabetes. It is answered.
- Press the example **Metformin and HbA1c above 5.7**, then count.

Say: the first is answered. The second looks harmless, but subtracting our published research answer from it would
isolate a few people, so it is refused. Restart the server and ask again: still refused.

**5. Attack ourselves (40 s)**
On **Attack test**, choose "Combine four answers" and play it against each defence. Then press "Run the attacks". (Or run `python -m clinical attack --out out-demo`.)

Say: refusing small counts is not enough. Checking pairs stops the first attack but not the second. Checking all
past queries together stops both.

Then show **Data quality** for a moment: the same numbers as step 1.

**6. Close (10 s)**
Say: refusals still leak a little, so for real use we would add logins, query budgets and noise.
