# Demo video

[demo.mp4](https://cdn.jsdelivr.net/gh/T-Rajeev30/mini-clinical-data-platform@6abc1d8/video/demo.mp4) is the 38-second demo. GitHub cannot play it on its own page, so the link streams this same file. These are the files that made it.

| File | Job |
|---|---|
| `voice/lines.txt` | the script, one spoken line per row |
| `voice.py` | speaks it with Kokoro, a free speech engine that runs offline |
| `short.py` | writes the demo: every cut is timed to the voice |
| `tests.txt` | output of the bad-input tests, shown in the demo |
| `build.py` | writes an earlier 65-second explainer; `short.py` reuses its styles |
| `remotion/` | draws the crowd of dots |
| `render.sh`, `black.sh` | make the video file, and look for black frames |

This is a record of how it was made, not a one-command build. The music and sound effects are licensed, and the voice
model is large, so they are left out. The research count is read from `answer.txt`, which git ignores.
