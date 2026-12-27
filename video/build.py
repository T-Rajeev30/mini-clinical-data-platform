"""Writes the HyperFrames film: one file per scene, cut on the bars of a 110 BPM track."""
from pathlib import Path
ANSWER = Path("answer.txt").read_text().strip()   # git-ignored: write your own run's research count there
FILM = Path(__file__).parent / "film"
BEAT = 60 / 110
BAR = 4 * BEAT
OVERLAP = 0.6      # a scene stays under the next one while that one wipes in

CSS = """
@font-face { font-family: "Atkinson"; src: url("assets/fonts/atkinson.woff2"); font-weight: 200 800; }
#root { position: absolute; inset: 0; overflow: hidden; font-family: "Atkinson", sans-serif; color: #ffffff; }
.stage { position: absolute; inset: 0; background: #33234f; }
.stage video { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; }
.words { position: absolute; left: 110px; width: 700px; line-height: 1.04; letter-spacing: -0.02em; font-weight: 700; }
.light { background: #ffffff; color: #231a35; }
.dots { position: absolute; left: 110px; top: 290px; display: grid; grid-template-columns: repeat(12, 58px); gap: 18px; }
.dots i { width: 58px; height: 58px; border-radius: 50%; background: #d5cbea; display: block; }
.title { position: absolute; left: 110px; top: 110px; width: 1700px; font-size: 84px; line-height: 1.05; font-weight: 700; letter-spacing: -0.02em; }
.ask { position: absolute; left: 1090px; width: 720px; display: flex; justify-content: space-between; align-items: baseline; font-size: 46px; }
.ask b { font-size: 76px; line-height: 1; }
.sum { position: absolute; left: 110px; top: 735px; width: 1700px; font-size: 170px; line-height: 1; font-weight: 700; letter-spacing: -0.02em; white-space: nowrap; }
.sum span { display: inline-block; }
.after { position: absolute; left: 110px; top: 930px; width: 1700px; font-size: 54px; }
"""
scenes = []

def scene(id, bars, html, js, css="", overlap=True):
    start = sum(s["bars"] for s in scenes) * BAR
    length = bars * BAR
    scenes.append(dict(id=id, bars=bars, start=start, slot=length + (OVERLAP if overlap else 0)))
    (FILM / "compositions" / f"{id}.html").write_text(f"""<template>
  <style>{CSS}{css}</style>
  <div id="root" data-composition-id="{id}" data-width="1920" data-height="1080">
{html}
  </div>
  <script>
    (() => {{
      const tl = gsap.timeline({{ paused: true }});
      const B = {BEAT:.6f};   // one beat
      const land = (what, at, extra = {{}}) => tl.fromTo(what, {{ opacity: 0, filter: "blur(10px)" }}, {{ opacity: 1, filter: "blur(0px)", duration: 0.2, ease: "power4.out", ...extra }}, at);
      const pop = (what, at) => tl.fromTo(what, {{ opacity: 0, scale: 0.5 }}, {{ opacity: 1, scale: 1, duration: 0.45, ease: "back.out(1.6)" }}, at);
{js}
      window.__timelines["{id}"] = tl;
    }})();
  </script>
</template>
""")

def video(id, src, seconds, start=0, extra=""):
    return f'<video id="{id}" class="clip" muted playsinline src="assets/video/{src}.mp4" data-start="{start}" data-duration="{seconds:.3f}" data-track-index="1" {extra}></video>'

def clip(id, cls, start, end, inner, style="", tag="div", lane=2):
    return f'    <{tag} id="{id}" class="clip {cls}" data-start="{start:.3f}" data-duration="{end - start:.3f}" data-track-index="{lane}" style="{style}">{inner}</{tag}>'

# 1. You are one dot
end = 3 * BAR + OVERLAP
scene("hook", 3, "\n".join([
    f'    <div class="stage">{video("hook-video", "hook", end)}</div>',
    clip("hook-you", "words", 0, 2.6, '<span id="hook-you-in">Imagine this dot is you</span>', "top: 360px; font-size: 132px;"),
    clip("hook-crowd", "words", 3.4, end, '<span id="hook-crowd-in">You are one of 3,539 patients</span>', "top: 330px; font-size: 118px;"),
]), """
      tl.fromTo("#hook-you-in", { opacity: 1 }, { opacity: 0, duration: 0.2, ease: "power2.in" }, 2.35);
      land("#hook-crowd-in", 3.45);""")

# 2. The record is disguised
rows = [("Name", "Asha Example", "Removed"), ("Patient ID", "p-17", "9c41e07b…"),
        ("First dose", "10 Mar 2015", "22 Jan 2015"), ("Blood test", "9 Apr 2015", "21 Feb 2015"),
        ("Drug", "Metformin 500 MG Oral Tablet", "metformin")]
end = 4 * BAR + OVERLAP
body = "".join(f"""
      <div class="row" style="top: {330 + i * 122}px"><span class="label">{a}</span>
        <span class="old"><span id="clean-old{i}">{b}</span><i id="clean-line{i}"></i></span><b id="clean-new{i}">{c}</b></div>""" for i, (a, b, c) in enumerate(rows))
scene("clean", 4, f"""    <div class="stage light" id="clean-stage">
      <div class="title">Your record comes in, and gets a disguise</div>{body}
      <div id="clean-gap" class="gap">Still 30 days apart</div>
      <div class="note">A made-up record</div>
    </div>""", """
      tl.fromTo("#clean-stage", { clipPath: "circle(0px at 1268px 503px)" }, { clipPath: "circle(1500px at 1268px 503px)", duration: 0.55, ease: "power2.in" }, 0);
      for (let i = 0; i < 5; i++) {
        const at = B * (3 + i * 1.5);
        tl.fromTo("#clean-line" + i, { scaleX: 0 }, { scaleX: 1, duration: 0.25, ease: "power3.inOut" }, at);
        tl.fromTo("#clean-old" + i, { opacity: 1 }, { opacity: 0.45, duration: 0.25 }, at);
        tl.fromTo("#clean-new" + i, { opacity: 0, clipPath: "inset(0 100% 0 0)" }, { opacity: 1, clipPath: "inset(0 0% 0 0)", duration: 0.4, ease: "power3.out" }, at + 0.18);
      }
      land("#clean-gap", B * 11);""", """
.row { position: absolute; left: 110px; width: 1700px; height: 122px; border-top: 3px solid #d5cbea; display: grid; grid-template-columns: 330px 830px 1fr; align-items: center; font-size: 56px; }
.label { color: #61567a; font-size: 44px; }
.old { position: relative; justify-self: start; white-space: nowrap; }
.old i { position: absolute; left: -8px; right: -8px; top: 54%; height: 6px; background: #b8152f; transform-origin: left center; }
.row b { color: #5a3ea6; font-size: 64px; white-space: nowrap; }
.gap { position: absolute; left: 1640px; top: 610px; width: 190px; font-size: 40px; line-height: 1.1; font-weight: 700; color: #231a35; border-left: 6px solid #ffc83d; padding: 28px 0 28px 22px; }
.note { position: absolute; left: 110px; top: 970px; font-size: 36px; color: #61567a; }
""")

# 3. A question returns only a number (the dots light from 3.2 s in the Remotion shot)
end = 4 * BAR + OVERLAP
scene("answer", 4, f"""    <div class="stage" id="answer-stage">{video("answer-video", "answer", end)}
      <div class="words" style="top: 130px; width: 660px; font-size: 58px; line-height: 1.2; font-weight: 500; letter-spacing: 0"><span id="answer-q">How many adults with diabetes started metformin, then had an HbA1c above 5.7?</span></div>
      <div class="words" id="answer-n" style="top: 500px; font-size: 380px; line-height: .9; color: #ffc83d; letter-spacing: -0.04em">0</div>
      <div class="words" style="top: 870px; font-size: 68px"><span id="answer-only">Only the number leaves</span></div>
    </div>""", """
      tl.fromTo("#answer-stage", { clipPath: "inset(0 0 0 100%)" }, { clipPath: "inset(0 0 0 0%)", duration: 0.5, ease: "power3.inOut" }, 0);
      land("#answer-q", 0.45);
      tl.fromTo("#answer-n", { opacity: 0 }, { opacity: 1, duration: 0.15 }, 3.2);
      tl.fromTo("#answer-n", { textContent: 0 }, { textContent: ANSWER, snap: { textContent: 1 }, duration: 1.6, ease: "none" }, 3.25);
      land("#answer-only", B * 11);""".replace("ANSWER", ANSWER))

# 4. The twist
scene("twist", 2, """    <div class="stage" id="twist-stage" style="background: #ffc83d; color: #231a35">
      <div class="words" style="top: 330px; width: 1750px; font-size: 152px"><span id="twist-a">Every answer looks safe</span></div>
      <div class="words" style="top: 580px; width: 1750px; font-size: 152px"><span id="twist-b">Until you do the sums</span></div>
    </div>""", """
      tl.fromTo("#twist-stage", { clipPath: "circle(0px at 330px 660px)" }, { clipPath: "circle(2000px at 330px 660px)", duration: 0.5, ease: "power2.in" }, 0);
      land("#twist-a", 0.42);
      land("#twist-b", B * 4);""")

# 5 and 6. Four counts, then the same four with the auditor
ASKS = [("Has condition A", 40), ("Has A, takes drug B", 24), ("Has A, takes drug C", 24), ("Has A, takes both", 12)]
def grid(prefix):
    return f'<div class="dots">{"".join(f"""<i id="{prefix}-d{i}"></i>""" for i in range(60))}</div>'
def asks(prefix, last):
    return "".join(f"""
      <div class="ask" id="{prefix}-ask{i}" style="top: {292 + i * 96}px"><span>{q}</span><b id="{prefix}-n{i}">{last if i == 3 and last else n}</b></div>""" for i, (q, n) in enumerate(ASKS))
SETS = "const SETS = [[0, 40], [0, 24], [0, 12, 24, 36], [0, 12]]; const inSet = (s, i) => (i >= s[0] && i < s[1]) || (s.length > 2 && i >= s[2] && i < s[3]);"

scene("attack", 6, f"""    <div class="stage light">
      <div class="title">Take 60 made-up people. Ask four questions</div>
      {grid("attack")}{asks("attack", None)}
      <div class="sum" id="attack-sum"><span id="attack-s0">40</span> <span id="attack-s1">− 24</span> <span id="attack-s2">− 24</span> <span id="attack-s3">+ 12</span> <span id="attack-s4" style="color: #b8152f">= 4</span></div>
      <div class="after" id="attack-after">Four big, safe answers just singled out four people</div>
    </div>""", f"""
      {SETS}
      const lit = "#5a3ea6", rest = "#d5cbea";
      SETS.forEach((set, q) => {{
        const at = B * (2 + q * 4);
        land("#attack-ask" + q, at);
        pop("#attack-n" + q, at + B);
        for (let i = 0; i < 60; i++) {{
          const was = q > 0 && inSet(SETS[q - 1], i), now = inSet(set, i);
          if (was !== now) tl.fromTo("#attack-d" + i, {{ backgroundColor: was ? lit : rest }}, {{ backgroundColor: now ? lit : rest, duration: 0.3, immediateRender: false }}, at + B + (i % 12) * 0.012);
        }}
      }});
      for (let i = 0; i < 4; i++) land("#attack-s" + i, B * (16 + i * 0.75));
      for (let i = 0; i < 12; i++) tl.fromTo("#attack-d" + i, {{ backgroundColor: lit }}, {{ backgroundColor: rest, duration: 0.3, immediateRender: false }}, B * 18);
      pop("#attack-s4", B * 20);
      for (let i = 36; i < 40; i++) {{
        tl.fromTo("#attack-d" + i, {{ backgroundColor: rest }}, {{ backgroundColor: "#d3203c", duration: 0.15, immediateRender: false }}, B * 20);
        tl.fromTo("#attack-d" + i, {{ scale: 1 }}, {{ scale: 1.22, duration: 0.5, ease: "back.out(3)" }}, B * 20);
      }}
      land("#attack-after", B * 20.6);""")

scene("auditor", 4, f"""    <div class="stage" id="auditor-stage">
      <div class="title"><span id="auditor-title">Our auditor checks all the answers together</span></div>
      {grid("auditor")}{asks("auditor", "Refused")}
      <div class="sum" id="auditor-sum">40 − 24 − 24 + <span id="auditor-a" style="color: #ff9ca3">?</span> = <span id="auditor-b" style="color: #ff9ca3">?</span></div>
      <div class="after" id="auditor-after">Without the last number, nobody can be singled out</div>
    </div>""", """
      tl.fromTo("#auditor-stage", { clipPath: "inset(0 0 100% 0)" }, { clipPath: "inset(0 0 0% 0)", duration: 0.6, ease: "power2.inOut" }, 0);
      tl.fromTo("#auditor-n3", { opacity: 0, scale: 2.2 }, { opacity: 1, scale: 1, duration: 0.3, ease: "power4.in" }, B * 5.45);
      land("#auditor-sum", B * 8);
      pop("#auditor-a", B * 8.5);
      pop("#auditor-b", B * 9);
      land("#auditor-after", B * 10);""", """
#auditor-stage .dots i { background: #8a72c4; }
#auditor-n3 { font-size: 64px; color: #ff9ca3; transform-origin: right center; }
""")

# 7. The real app
end = 3 * BAR + OVERLAP
scene("proof", 3, f"""    <div class="stage" style="background: #cbb9f2; color: #231a35">
      <div class="title" style="top: 70px">The real app does it on the real data</div>
      <div id="proof-window">{video("proof-video", "app", end)}</div>
    </div>""", """
      tl.fromTo("#proof-window", { y: 900 }, { y: 0, duration: 0.6, ease: "expo.out" }, 0);
      tl.fromTo("#proof-window", { scale: 1 }, { scale: 1.42, duration: 0.8, ease: "power2.inOut", immediateRender: false }, 4.12);""", """
#proof-window { position: absolute; left: 130px; top: 220px; width: 1660px; height: 813px; overflow: hidden; border-radius: 26px; transform-origin: 72% 12%; box-shadow: 0 30px 60px rgb(35 26 53 / .3); }
#proof-window video { width: 1660px; height: 813px; }
""")

# 8. Back to the crowd
end = 4 * BAR
scene("close", 4, f"""    <div class="stage">{video("close-video", "blend", end)}
      <div class="words" style="top: 210px; font-size: 118px"><span id="close-a">Ask about the crowd</span></div>
      <div class="words" style="top: 480px; font-size: 118px; color: #ffc83d"><span id="close-b">Not the person</span></div>
      <div class="words" id="close-c" style="top: 800px; font-size: 48px; font-weight: 600; letter-spacing: 0; line-height: 1.3">Mini Clinical Data Platform<br><span style="font-size: 36px; font-weight: 400; color: #cdbfeb">github.com/T-Rajeev30/<br>mini-clinical-data-platform</span></div>
    </div>""", """
      land("#close-a", B * 4);
      land("#close-b", B * 6);
      land("#close-c", B * 8);""", overlap=False)

# Root: scenes, music and effects
total = sum(s["bars"] for s in scenes) * BAR
at = {s["id"]: s["start"] for s in scenes}
hosts = "\n".join(f'      <div id="{s["id"]}" data-composition-id="{s["id"]}" data-composition-src="compositions/{s["id"]}.html" data-start="{s["start"]:.3f}" '
                  f'data-duration="{s["slot"]:.3f}" data-track-index="{1 + i % 2}" data-track-kind="graphics" data-width="1920" data-height="1080" style="z-index: {i + 1}"></div>'
                  for i, s in enumerate(scenes))
hits = [("whoosh", at["clean"], .5), ("whoosh-short", at["answer"], .45), ("pop", at["answer"] + 3.2, .5), ("whoosh", at["twist"], .5)]
hits += [("pop", at["attack"] + BEAT * (3 + q * 4), .5) for q in range(4)]
hits += [("impact-bass-1", at["attack"] + BEAT * 20, .7), ("whoosh-short", at["auditor"], .45), ("impact-bass-1", at["auditor"] + BEAT * 5.9, .7),
         ("whoosh", at["proof"], .45), ("click", at["proof"] + 3.69, .7), ("whoosh-short", at["close"], .4)]
LENGTH = {"whoosh": .57, "whoosh-short": .57, "pop": .72, "impact-bass-1": 2.11, "click": .36}
sfx = "\n".join(f'      <audio id="sfx-{i}" class="clip" src="assets/sfx/{n}.mp3" data-start="{t:.3f}" data-duration="{LENGTH[n]}" data-track-index="5" data-volume="{v}"></audio>'
                for i, (n, t, v) in enumerate(hits))
loop = 16 * BAR
(FILM / "index.html").write_text(f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <title>You are one dot</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: 1920px; height: 1080px; overflow: hidden; background: #33234f; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total:.3f}" data-width="1920" data-height="1080">
{hosts}
      <audio id="music-1" class="clip" src="assets/bgm.wav" data-start="0" data-duration="{loop:.3f}" data-track-index="4" data-volume="0.5"></audio>
      <audio id="music-2" class="clip" src="assets/bgm.wav" data-start="{loop:.3f}" data-duration="{total - loop:.3f}" data-track-index="4" data-volume="0.5" data-fade-out="2.5"></audio>
{sfx}
    </div>
    <script>
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
""")
print(f"{total:.2f} s", {k: round(v, 2) for k, v in at.items()})
