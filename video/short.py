"""Writes the short film in short/. Every cut follows the voice: run voice.py first."""
import re, subprocess, numpy as np, soundfile as sf
from pathlib import Path
ANSWER = Path("answer.txt").read_text().strip()   # git-ignored: write your own run's research count there
OUT = Path("short"); GAP = 0.10; TAIL = 1.9
V = {}; t = 0.05                                   # the voice starts straight away
ORDER = [1, 2, 3, 4, 5, 11, 6, 7, 8, 9, 10]          # line 11, the bad-input tests, plays after line 5
for n in ORDER:
    a, rate = sf.read(f"voice/final/v{n}.wav"); d = len(a) / rate
    w = int(.02 * rate); quiet = np.array([np.abs(a[i:i + w]).max() < .02 for i in range(0, len(a) - w, w)])
    parts, run = [0.0], 0                           # where speech restarts after a pause
    for i, q in enumerate(quiet):
        if q: run += 1
        else:
            if run >= 5: parts.append(i * .02)
            run = 0
    V[n] = dict(at=t, len=d, parts=[round(t + p, 3) for p in parts], end=t + d)
    t += d + GAP + (0.3 if n == 5 else 0)          # a moment to read the shifted date
total = round(t - GAP + TAIL, 2)
part = lambda n, i: V[n]["parts"][min(i, len(V[n]["parts"]) - 1)]
CSS = re.search(r'CSS = """(.*?)"""', Path("build.py").read_text(), re.S).group(1) + ".big{position:absolute;font-weight:700;letter-spacing:-.03em;line-height:.95;white-space:nowrap}"
scenes = []

def scene(id, first, last, html, js, css=""):
    """A scene covers voice lines first..last. In the JavaScript, times are film times: T(x)."""
    start = 0 if first == 1 else V[first]["at"] - 0.08
    end = total if last == 10 else V[ORDER[ORDER.index(last) + 1]]["at"] - 0.08
    scenes.append((id, start, end - start))
    html = html.replace("LEN", f"{end - start:.3f}")
    (OUT / "compositions" / f"{id}.html").write_text(f"""<template>
  <style>{CSS}{css}</style>
  <div id="root" data-composition-id="{id}" data-width="1920" data-height="1080">
{html}
  </div>
  <script>
    (() => {{
      const tl = gsap.timeline({{ paused: true }});
      const T = (x) => Math.max(0, x - {start:.3f});
      const slam = (what, at) => tl.fromTo(what, {{ opacity: 0, scale: 1.7 }}, {{ opacity: 1, scale: 1, duration: 0.16, ease: "power4.in" }}, T(at));
      const land = (what, at) => tl.fromTo(what, {{ opacity: 0, y: 40 }}, {{ opacity: 1, y: 0, duration: 0.2, ease: "power4.out" }}, T(at));
{js}
      window.__timelines["{id}"] = tl;
    }})();
  </script>
</template>
""")

def shot(id, src, hit, at):
    """Cuts a shot so that its moment `hit` (s) falls on film time `at`, holding the first frame if needed."""
    shift = hit - at                               # both measured from the start of the scene
    pre = f"trim=start={shift:.3f},setpts=PTS-STARTPTS" if shift > 0 else f"tpad=start_mode=clone:start_duration={-shift:.3f}"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"film/assets/video/{src}.mp4", "-an", "-vf", pre + ",tpad=stop_mode=clone:stop_duration=6,fps=30",
                    "-crf", "14", "-preset", "fast", "-pix_fmt", "yuv420p", str(OUT / f"assets/video/{id}.mp4")], check=True)
    return f'<video id="{id}-v" class="clip" muted playsinline src="assets/video/{id}.mp4" data-start="0" data-duration="LEN" data-track-index="1"></video>'

# 1. The hook: the four numbers are on screen from the first frame
sums = ["40", "− 24", "− 24", "+ 12"]
scene("threat", 1, 1, """    <div class="stage" style="background:#ffc83d;color:#231a35">
      <div id="threat-all" style="position:absolute;inset:0">
      <div class="big" style="left:110px;top:120px;font-size:300px" id="threat-0">40</div><div class="big" style="left:1010px;top:120px;font-size:300px" id="threat-1">24</div>
      <div class="big" style="left:110px;top:420px;font-size:300px" id="threat-2">24</div><div class="big" style="left:1010px;top:420px;font-size:300px" id="threat-3">12</div></div>
      <div class="big" style="left:110px;top:800px;font-size:150px"><span id="threat-w" style="display:inline-block">These can expose you</span></div>
    </div>""", f"""
      tl.fromTo("#threat-all", {{ scale: 1.12 }}, {{ scale: 1, duration: 0.35, ease: "power4.out" }}, 0);
      slam("#threat-w", {V[1]["at"] + .3:.3f});""")

# 2. The sum
dots = "".join(f'<i id="sum-d{i}"></i>' for i in range(60))
boom = part(2, 1); p = [round(V[2]["at"] + (boom - V[2]["at"]) * x, 3) for x in (0, .15, .45, .74)]
scene("sum", 2, 2, f"""    <div class="stage light">
      <div class="dots" style="left:110px;top:70px;grid-template-columns:repeat(12,84px);gap:24px" id="sum-dots">{dots}</div>
      <div class="big" id="sum-4" style="left:1480px;top:120px;font-size:520px;color:#b8152f">4</div>
      <div class="sum" style="top:660px;font-size:190px">{" ".join(f'<span id="sum-s{i}">{s}</span>' for i, s in enumerate(sums))}</div>
      <div class="big" id="sum-after" style="left:110px;top:890px;font-size:104px;color:#b8152f">people, singled out</div>
    </div>""", f"""
      {p}.forEach((at, i) => slam("#sum-s" + i, at));
      slam("#sum-4", {boom:.3f}); land("#sum-after", {boom + .1:.3f});
      // who is left after each step: 40, then minus B, then minus C, which leaves dots 36 to 39
      [[0, 40, true, 0], [0, 24, false, 1], [24, 36, false, 2]].forEach(([from, to, on, step]) => {{
        for (let i = from; i < to; i++) tl.fromTo("#sum-d" + i, {{ backgroundColor: on ? "#d5cbea" : "#5a3ea6" }}, {{ backgroundColor: on ? "#5a3ea6" : "#d5cbea", duration: 0.2, immediateRender: false }}, T({p}[step]) + (i - from) * 0.012);
      }});
      for (let i = 36; i < 40; i++) tl.fromTo("#sum-d" + i, {{ backgroundColor: "#5a3ea6", scale: 1 }}, {{ backgroundColor: "#d3203c", scale: 1.25, duration: 0.2, ease: "back.out(3)", immediateRender: false }}, T({boom:.3f}));""",
      ".dots i{width:84px;height:84px}")

# 3. The platform
scene("platform", 3, 3, f"""    <div class="stage">{shot("platform", "blend", 2.2, 0)}
      <div class="words" style="top:330px;font-size:130px"><span id="platform-a" style="display:inline-block">Mini Clinical Data Platform</span></div>
    </div>""", f"""
      land("#platform-a", {V[3]["at"]:.3f});""")

# 4 and 5. Clean and protect
scene("clean", 4, 5, """    <div class="stage light">
      <div class="big" style="left:110px;top:90px;font-size:370px;color:#5a3ea6" id="clean-in">1,891,032</div>
      <div class="big" style="left:110px;top:445px;font-size:80px;letter-spacing:0;font-weight:500" id="clean-in2">messy rows in</div>
      <div class="big" style="left:110px;top:575px;font-size:370px;color:#b8152f" id="clean-out">26,795</div>
      <div class="big" style="left:110px;top:930px;font-size:80px;letter-spacing:0;font-weight:500" id="clean-out2">bad ones rejected, each with a reason</div>
    </div>
    <div class="stage" id="clean-hide">
      <div class="big" style="left:110px;top:120px;font-size:84px;color:#cbb9f2;font-weight:500" >Name</div>
      <div class="big" style="left:110px;top:230px;font-size:190px"><span id="clean-name">Asha Example</span><i id="clean-bar"></i></div>
      <div class="big" style="left:110px;top:570px;font-size:84px;color:#cbb9f2;font-weight:500">First dose</div>
      <div class="big" style="left:110px;top:680px;font-size:190px" id="clean-d1">10 Mar 2015</div>
      <div class="big" style="left:110px;top:680px;font-size:190px;color:#ffc83d" id="clean-d2">22 Jan 2015</div>
      <div class="big" style="left:110px;top:980px;font-size:36px;letter-spacing:0;font-weight:400;color:#cdbfeb">A made-up record</div>
    </div>""", f"""
      land("#clean-in", {V[4]["at"]:.3f}); land("#clean-in2", {V[4]["at"] + .9:.3f});
      slam("#clean-out", {part(4, 1):.3f}); land("#clean-out2", {part(4, 1) + .9:.3f});
      tl.fromTo("#clean-hide", {{ clipPath: "inset(0 0 0 100%)" }}, {{ clipPath: "inset(0 0 0 0%)", duration: 0.22, ease: "power3.inOut" }}, T({V[5]["at"] - .12:.3f}));
      tl.fromTo("#clean-bar", {{ scaleX: 0 }}, {{ scaleX: 1, duration: 0.25, ease: "power3.inOut" }}, T({V[5]["at"] + .3:.3f}));
      tl.fromTo("#clean-d1", {{ opacity: 1, y: 0 }}, {{ opacity: 0, y: -80, duration: 0.2, ease: "power2.in" }}, T({part(5, 1) + .02:.3f}));
      tl.fromTo("#clean-d2", {{ opacity: 0, y: 80 }}, {{ opacity: 1, y: 0, duration: 0.25, ease: "power4.out" }}, T({part(5, 1) + .15:.3f}));""",
      "#clean-bar{position:absolute;left:-14px;right:-14px;top:-6px;bottom:-22px;background:#ffc83d;transform-origin:left center}")

# 11. The bad-input tests: real output, saved in tests.txt
*tests, result = Path("tests.txt").read_text().splitlines()
names = "".join(f'<div id="tests-{i}">{t.replace(" PASSED", "")} <b>PASSED</b></div>' for i, t in enumerate(tests))
done = V[11]["parts"][-1]
scene("tests", 11, 11, f"""    <div class="stage" style="background:#150d22">
      <div id="tests-list">{names}</div>
      <div id="tests-done"><span id="tests-n">{result.split(" passed")[0].strip("= ")} passed</span></div>
    </div>""", f"""
      for (let i = 0; i < {len(tests)}; i++) land("#tests-" + i, {V[11]["at"]:.3f} + i * {(done - V[11]["at"]) * .75 / len(tests):.4f});
      tl.fromTo("#tests-done", {{ y: 260 }}, {{ y: 0, duration: 0.2, ease: "power4.out" }}, T({done - .1:.3f}));""", """
#tests-list{position:absolute;left:110px;top:60px;font-size:41px;line-height:1.3;white-space:nowrap}
#tests-list b{color:#ffc83d;margin-left:20px}
#tests-done{position:absolute;left:0;right:0;bottom:0;height:210px;background:#ffc83d;color:#231a35;display:flex;align-items:center;padding-left:110px;font-size:150px;font-weight:700;letter-spacing:-.03em}""")

# 6 and 7. The real question (the dots light at 3.2 s in the Remotion shot)
s6 = V[6]["at"] - .08
q = ["How many adults with", "diabetes started metformin,", "then had HbA1c above 5.7?"]
ask = part(6, 1); room = V[6]["end"] - ask
scene("answer", 6, 7, f"""    <div class="stage">{shot("answer6", "answer", 3.2, V[7]["at"] - s6)}
      <div class="words" style="top:120px;font-size:54px;font-weight:600;line-height:1.1;letter-spacing:-.01em;white-space:nowrap"><span id="answer-q" style="display:block;font-size:80px;color:#ffc83d;margin-bottom:34px">A real question</span>{"".join(f'<span id="answer-q{i}" style="display:block;margin-top:14px">{x}</span>' for i, x in enumerate(q))}</div>
      <div class="big" id="answer-n" style="left:100px;top:500px;font-size:420px;color:#ffc83d">{ANSWER}</div>
      <div class="big" id="answer-ok" style="left:110px;top:920px;font-size:56px;letter-spacing:0">Checked by separate code</div>
    </div>""", f"""
      land("#answer-q", {V[6]["at"]:.3f});
      [{ask:.3f}, {ask + room * .25:.3f}, {part(6, 2):.3f}].forEach((at, i) => land("#answer-q" + i, at));
      slam("#answer-n", {V[7]["at"]:.3f}); land("#answer-ok", {part(7, 1):.3f});""")

# 8 and 9. The real app refuses (its Refused appears at 4.0 s)
s8 = V[8]["at"] - .08
scene("refuse", 8, 9, f"""    <div class="stage" style="background:#cbb9f2;color:#231a35">
      <div id="refuse-win">{shot("refuse", "app", 4.0, V[9]["at"] - s8)}</div>
      <div id="refuse-band"><span id="refuse-t">Every answer is checked against all the old ones</span></div>
    </div>""", f"""
      tl.fromTo("#refuse-win", {{ scale: 1 }}, {{ scale: 1.6, duration: 0.3, ease: "power4.inOut" }}, T({V[9]["at"] - .12:.3f}));
      tl.fromTo("#refuse-band", {{ y: 220 }}, {{ y: 0, duration: 0.25, ease: "power4.out" }}, T({part(9, 1):.3f}));""", """
#refuse-win{position:absolute;inset:0;transform-origin:88% 8%}
#refuse-win video{position:absolute;left:0;top:0;width:1920px;height:1080px;object-fit:cover;object-position:top}
#refuse-band{position:absolute;left:0;right:0;bottom:0;height:200px;background:#ffc83d;display:flex;align-items:center;padding-left:110px;font-size:76px;font-weight:700;letter-spacing:-.02em}""")

# 10. The line to remember
scene("close", 10, 10, f"""    <div class="stage">{shot("close", "blend", 3, 0)}
      <div class="words" style="top:200px;font-size:128px"><span id="close-a" style="display:block">Ask about the crowd</span></div>
      <div class="words" style="top:490px;font-size:128px;color:#ffc83d"><span id="close-b" style="display:block">Not the person</span></div>
      <div class="words" id="close-c" style="top:830px;font-size:44px;font-weight:600;letter-spacing:0;line-height:1.3">github.com/T-Rajeev30/<br>mini-clinical-data-platform</div>
    </div>""", f"""
      land("#close-a", {V[10]["at"]:.3f}); slam("#close-b", {part(10, 1):.3f}); land("#close-c", {part(10, 1) + .3:.3f});""")

# Sound: voice in front, music ducking under it, a hit on each big moment
hits = [("impact-bass-1", 0, .8), ("impact-bass-1", boom, .9), ("whoosh-short", V[3]["at"] - .2, .5), ("pop", part(4, 1), .6), ("whoosh-short", V[5]["at"] - .2, .5),
        ("whoosh-short", V[11]["at"] - .2, .5), ("impact-bass-1", done, .7), ("whoosh-short", s6 - .1, .5), ("impact-bass-1", V[7]["at"], .8), ("whoosh-short", s8 - .1, .5), ("click", V[9]["at"] - .3, .8), ("impact-bass-1", V[9]["at"], 1), ("whoosh-short", V[10]["at"] - .2, .5)]
cmd = ["ffmpeg", "-v", "error", "-y"]; f = []
for k, n in enumerate(V): cmd += ["-i", f"voice/final/v{n}.wav"]; f.append(f"[{k}:a]aresample=48000,adelay={V[n]['at']*1000:.0f}:all=1[v{n}]")
cmd += ["-stream_loop", "1", "-i", "film/assets/bgm.wav"]
for i, (n, at, vol) in enumerate(hits): cmd += ["-i", f"film/assets/sfx/{n}.mp3"]; f.append(f"[{12+i}:a]aresample=48000,volume={vol*.6:.2f},aformat=channel_layouts=stereo,adelay={max(0,at)*1000:.0f}:all=1[h{i}]")
f += ["".join(f"[v{n}]" for n in V) + "amix=11:normalize=0,highpass=f=80,equalizer=f=3500:t=q:w=1:g=3,acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=2,loudnorm=I=-16:TP=-2,aresample=48000,apad,atrim=0:%s,aformat=channel_layouts=stereo,asplit[vo][key]" % total,
      f"[11:a]aresample=48000,atrim=0:{total},volume=0.45,afade=t=out:st={total-1.2}:d=1.2,aformat=channel_layouts=stereo[m]",
      "[m][key]sidechaincompress=threshold=0.03:ratio=5:attack=15:release=250[duck]",
      "[vo][duck]" + "".join(f"[h{i}]" for i in range(len(hits))) + f"amix={2+len(hits)}:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=7,aformat=sample_rates=48000:channel_layouts=stereo[o]"]
subprocess.run(cmd + ["-filter_complex", ";".join(f), "-map", "[o]", "-t", str(total), str(OUT / "assets/sound.wav")], check=True)

hosts = "\n".join(f'      <div id="{i}" data-composition-id="{i}" data-composition-src="compositions/{i}.html" data-start="{s:.3f}" data-duration="{d:.3f}" data-track-index="1" data-track-kind="graphics" data-width="1920" data-height="1080"></div>' for i, s, d in scenes)
(OUT / "index.html").write_text(f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <title>Four harmless numbers</title>
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>* {{ margin: 0; padding: 0; box-sizing: border-box; }} html, body {{ width: 1920px; height: 1080px; overflow: hidden; background: #33234f; }}</style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1920" data-height="1080">
{hosts}
      <audio id="sound" class="clip" src="assets/sound.wav" data-start="0" data-duration="{total}" data-track-index="4" data-volume="1"></audio>
    </div>
    <script>window.__timelines["main"] = gsap.timeline({{ paused: true }});</script>
  </body>
</html>
""")
print("total", total); [print(n, round(v["at"], 2), round(v["len"], 2), v["parts"]) for n, v in V.items()]
