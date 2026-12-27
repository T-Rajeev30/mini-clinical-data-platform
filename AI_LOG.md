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

## After stage 7: a stronger auditor and flexible questions (27 Dec 2026)
- **I asked for** more depth once the main version worked.
- **AI did:** closed the known auditor limit above, and made every part of the research question an option in both the pipeline and the separate check.
- **What it took:** about 198,000 random queries showed no gap in the old auditor, and a first hand-built attack was also blocked. A second one, with nine queries that hide a group in two partial results, beat the whole old auditor. It is now a test, and the last query is refused.
- **AI got wrong:** it first quoted "58 of 82" ordinary queries answered, but that measurement changed from run to run. With a fixed order, five runs gave 63% to 74%.

## Website (27 Dec 2026)
- **I asked for** a web interface covering everything.
- **AI did:** built it on the existing API with no framework, sent every count through the same auditor, and clicked through each page in a real browser.
- **AI got wrong:** the menus first showed rare labels such as "ALT (Elevated)" for a common test. They now use each code's most common name.
- **Left out:** starting the pipeline from the browser, so that a web page can never make the server read a folder.

## Friendlier website (27 Dec 2026)
- **I asked for** a more interactive, easier website that also shows what we built.
- **AI did:** added a first page that follows the data through five steps, example questions, menus you can search, reasons behind a refusal, and a practice puzzle on 60 made-up people. The puzzle's outcomes come from the real auditor code.
- **AI got wrong:** a mistyped menu choice was "restored" as the typo, and one example question was refused straight away. Both were found in browser checks and fixed.

## React website (28 Dec 2026)
- **I asked for** the interface in React, designed with design guidance, and a way to explore it.
- **AI did:** rebuilt the pages as React components, drew all patients as a crowd of dots that lights up with each answer, and added a guided tour. The built files are committed, so running the platform still needs only Python.
- **AI got wrong:** the first opening screen cut dots in half, and one sentence read badly ("metformin with Diabetes later had"). Both were changed after looking at screenshots.

## Demo video (28 Dec 2026)
- **I asked for** a motion-graphics explainer made with Remotion and HyperFrames.
- **AI did:** made the explainer, and recorded a captioned walkthrough of the real app. The terminal scenes replay output from real runs with the waiting cut. This replaces the plan above to record the demo myself.
- **AI got wrong:** in the first recording its drawn cursor blocked the buttons, so no answers appeared, and the first finished film had four black frames. Both were found by checking the video and fixed.

## Short demo and architecture (28 Dec 2026)
- **I asked for** a demo under a minute with a strong opening and a good voice, and a clear architecture section in the README.
- **AI did:** cut the film to 38 seconds, with a computer-generated voice (Kokoro), and drew the architecture from the code.
- **AI got wrong:** it said a paid voice service was free to use, and it was not. It first typed a wrong row total on screen, and left out the bad-input tests that the brief asks for. All were fixed before publishing.

## Live demo (28 Dec 2026)
- **I asked for** the project to be deployed on Vercel.
- **AI did:** deployed the real code on 1,500 invented patients, because the brief says not to upload the data. A notice on every page says so.
- **AI got wrong:** its first invented patients had no small group for the second attack to find, so that attack showed nothing.
- **Limit:** Vercel restarts copies of the site, so the live demo's question history resets. On your own computer it survives restarts.
