# Mini Clinical Data Platform: write-up

**Design.** CSV text → rules → made-up IDs → shifted dates → DuckDB → audited counts. Raw rows stay in memory and never reach disk. Rules are plain SQL conditions in a list, so adding one is a one-line change. A separate script that shares no code with the pipeline answers the research question straight from the raw files, and the two match.

**Cleaning rules.** Every rejected row is logged by file, row number, rule and reason, and rows in must equal rows kept plus rows logged. On the hackathon data:

| Rule | Rows |
|---|---|
| Rejected: lab result impossible in its labelled unit | 25,546 |
| Rejected: exact duplicate, first copy kept | 1,249 |
| Changed: unit label rewritten in standard form | 14,699 |
| Changed: STOP before START, so STOP blanked | 70 |
| Flagged: dated after death (mostly cause-of-death entries) | 2,220 |

We also reject blank or impossible dates, events before birth, unknown patients, missing codes and units we cannot convert. *We do not trust unit labels alone.* 12,773 globulin results say g/L but hold g/dL numbers. Converting by label would have made them ten times too small, so we convert, check the result is possible, and reject it if not.

**Privacy.** Patient IDs become keyed HMAC codes. Names, addresses, ID numbers, encounter IDs and free text are dropped. The brief says to replace names; we drop them because nothing needs them. Each patient's dates move by one secret, non-zero shift of up to a year. Age is calculated before shifting and stored: about 7,200 ages would be wrong if recalculated afterwards (the number varies with the secret). The pipeline stops if the research answer changes.

**Our own feature: an auditor that checks all past queries together.** We measured the usual "refuse under 10" rule on this data. Asking for "lab above X" in small steps and subtracting could single out 2,649 of 3,539 patients. Comparing queries in pairs stops that, but four harmless-looking counts can still combine to isolate a few people. So the auditor row-reduces every answered query, as an attacker would, and refuses a new one if any result, or any sum of results, would isolate 1 to 9 patients. `python -m clinical attack` shows all three levels. The idea comes from Denning's tracker attacks (1979), Chin and Ozsoyoglu's work on query auditing (1982), and OpenSAFELY's guidance that hiding small counts does not stop secondary disclosure. The maths is not new; using it here, and measuring it on the data, is our contribution.

**Several queries that together reveal one person.** The history survives restarts, the published research answer counts as known, and every refusal looks the same. For real use we would add logins, a query budget per project and rounded or noisy counts.

**Limits.**

- Refusals can leak a little: a refusal hints that a small group exists.
- The auditor finds every group of 1 to 9 that adding and subtracting answers can isolate, or refuses if there is too much to check. It does not cover guesses from outside knowledge or other kinds of reasoning.
- It gets stricter over time. In five runs of 77 to 93 ordinary queries it answered 63% to 74%.
- It does not compare answers from before and after the data changes, and deleting its history resets it.
- Gaps between a patient's events are preserved and very old patients stand out, so the database itself must stay private.

**Left out, and why.** Logins (local demo only), differential privacy (exact counts were asked for), fixing mislabelled units (it would be a guess), and date or age filters in the general count query (each one makes singling people out easier; only the research question has them).

**AI log, in short.** An AI assistant wrote most of the code and tests under my direction. It got wrong: the size of the protein unit problem, a loader that crashed on badly encoded text, and a leak test that could not see inside compressed files. I rejected picking the original feature by AI opinion and asked for measured evidence. Full log: `AI_LOG.md`.
