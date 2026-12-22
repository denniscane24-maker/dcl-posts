#!/usr/bin/env python3
"""yt_clip.py : a YouTube link in, screen-recorded best moments out. Runs on the iMac, standard library only.
  find   URL SLUG [FROM_MIN TO_MIN]    Gemini watches the public link (nothing is downloaded) -> SLUG/moments.json + a short ranked list
  record URL SLUG [tall|wide] S-E ...  or: record URL SLUG [tall|wide] top3     plays those parts in Clip Recorder and records them
  words  SLUG                          word-timed transcript of each recording (needs the venv python), times also given in stream seconds
Claude reads the list, picks the story, records, then edits the recordings like any other footage."""
import json, os, re, subprocess, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
T = Path.home()/"dcl-tools"; ROOT = T/"ytrec"; sys.path.insert(0, str(T)); STEP = 600
PROMPT = """You are a short-form video editor for Dennis Cayne, a funny music creator. Watch AND listen to this part of his livestream and find moments that would work as a 15-45 second vertical clip for people who have never heard of him.
Kinds: funny (unexpected line, scream, reaction, chat joke), story (set-up then payoff), motivation (honest and quotable), music (a hook or reaction that lands instantly).
Return JSON only: {"moments":[{"start":"H:MM:SS","end":"H:MM:SS","kind":"funny|story|motivation|music","quote":"the exact words said at the strongest second","quote_at":"H:MM:SS","why":"one sentence","chat":"message text shown on screen that matters, never usernames, or empty","score":0-100}]}
Rules: times count from the start of the WHOLE video. Start on the first word of the line, not before. Quote only what is really said; never invent. Score hard: 80+ only if a stranger would laugh or stop scrolling. Skip jokes about race or religion, private information, and long stretches of other people's music. At most 5; fewer, or an empty list, is a good answer."""
def vid(u):
    m = re.search(r"(?:v=|youtu\.be/|/live/|/shorts/|/embed/|^)([\w-]{11})(?:[?&#/]|$)", u)
    return m.group(1) if m else sys.exit("not a YouTube link")
def sec(x):
    if isinstance(x, (int, float)): return float(x)
    s = 0
    for p in str(x).split(":"): s = s*60+float(p)
    return s
def info(v):
    try: return json.load(urllib.request.urlopen("https://www.youtube.com/oembed?format=json&url="+urllib.parse.quote(f"https://www.youtube.com/watch?v={v}", safe=""), timeout=20))
    except Exception as e: sys.exit(f"YouTube does not show this video publicly ({e})")
hms = lambda s: f"{int(s//3600)}:{int(s%3600//60):02d}:{int(s%60):02d}"
def find(u, slug, a=None, b=None):
    import watch_url as W                                   # existing tool: it holds the Gemini call and handles the key itself
    v = vid(u); print(info(v)["title"]); lo, hi = float(a or 0)*60, float(b)*60 if b else None
    def part(s):
        body = {"contents": [{"parts": [{"file_data": {"file_uri": f"https://www.youtube.com/watch?v={v}"}, "video_metadata": {"start_offset": f"{int(s)}s", "end_offset": f"{int(min(s+STEP+20, hi or 1e9))}s"}}, {"text": PROMPT+f"\nThis part runs from {hms(s)} to {hms(min(s+STEP+20, hi or 1e9))}."}]}], "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2, "mediaResolution": "MEDIA_RESOLUTION_LOW"}}
        for k in range(3):
            try:
                r = W.call(f"{W.API}/models/{W.MODEL}:generateContent", body); c = r["candidates"][0]["content"].get("parts", []); return json.loads("".join(p.get("text", "") for p in c) or "{}").get("moments", [])
            except SystemExit as e:
                if not re.search(r"error (429|500|503)", str(e)): return str(e)
                time.sleep(20*(k+1)); last = str(e)
            except (KeyError, json.JSONDecodeError) as e: last = f"unreadable answer: {e}"
        return last
    M, bad, s = [], [], lo
    while s < (hi or 6*3600):
        S = [s+k*STEP for k in range(3) if s+k*STEP < (hi or 6*3600)]
        with ThreadPoolExecutor(3) as e: R = list(e.map(part, S))
        for x, r in zip(S, R):
            if isinstance(r, str): bad.append(f"{hms(x)}: {r[:200]}"); continue
            for m in r:
                try: m["s"], m["e"] = sec(m["start"]), sec(m["end"])
                except ValueError: continue
                if x-30 <= m["s"] <= x+STEP+60 and 3 <= m["e"]-m["s"] <= 120: M.append(m)
                else: bad.append(f"{hms(x)}: dropped a moment with impossible time {m.get('start')}-{m.get('end')}")
        if any(isinstance(r, str) for r in R) and hi is None: break      # past the end of the video, or refused: reasons are printed
        s += 3*STEP
    M.sort(key=lambda m: -m.get("score", 0)); K = []
    for m in M:
        if all(m["s"] >= k["e"] or m["e"] <= k["s"] for k in K): K.append(m)
    d = ROOT/slug; d.mkdir(parents=True, exist_ok=True); (d/"moments.json").write_text(json.dumps({"video": v, "moments": K}, indent=1, ensure_ascii=False))
    for i, m in enumerate(K[:12], 1): print(f"{i}. [{m.get('score')}] {hms(m['s'])}-{hms(m['e'])} {m.get('kind')}: \"{m.get('quote','')}\" | {m.get('why','')}" + (f" | chat: {m['chat']}" if m.get("chat") else ""))
    print(len(K), "moments ->", d/"moments.json"); [print("note", b) for b in bad]
def record(u, slug, *a):
    v = vid(u); d = ROOT/slug; a = list(a); shape = a.pop(0) if a and a[0] in ("tall", "wide") else None
    if a and a[0].startswith("top"): a = [f"{max(0, m['s']-8):.1f}-{m['e']+8:.1f}" for m in json.loads((d/"moments.json").read_text())["moments"][:int(a[0][3:] or 3)]]     # wide margins: Gemini's times are approximate, exact cuts come from `words`
    if not a or not all(re.fullmatch(r"\d+(\.\d+)?-\d+(\.\d+)?", x) and sec(x.split("-")[1]) > sec(x.split("-")[0]) for x in a): sys.exit("give parts as START-END in seconds, or topN")
    d.mkdir(parents=True, exist_ok=True); log = d/"log.txt"
    def run(shape, a, d):
        d.mkdir(exist_ok=True); subprocess.run(["open", "-n", "-W", str(ROOT/"Clip Recorder.app"), "--args", v, str(d), shape, *a], check=True, timeout=sum(sec(x.split("-")[1])-sec(x.split("-")[0])+170 for x in a)); return (d/"log.txt").read_text()
    if not shape:                                           # 2 second look: a vertical stream shows black at both sides of a wide window
        q = sec(a[0].split("-")[0]); o = run("wide", [f"{q:.1f}-{q+2:.1f}"], d/"probe"); f = list((d/"probe").glob("rec_*.mp4"))
        if "FINISHED" not in o or not f: sys.exit(o)
        e = subprocess.run([str(T/"ffmpeg"), "-i", str(f[0]), "-vf", "cropdetect=24:2:0", "-f", "null", "-"], stderr=subprocess.PIPE, universal_newlines=True).stderr; w = [int(x) for x in re.findall(r"crop=(\d+):", e)]
        for x in f: x.unlink()
        shape = "tall" if w and w[-1] < 1000 else "wide"; print("shape:", shape)
    log.unlink() if log.exists() else None; print(run(shape, a, d))
    for r in json.loads((d/"rec.json").read_text()) if (d/"rec.json").exists() else []:
        n = r["want"][1]-r["want"][0]; c = [x for x, y in (("no sound", r["peak"] < .01), ("picture froze or stuttered", r["frames"] < n*8), ("playback was interrupted (ad or buffering): record again", abs(float(subprocess.run([str(T/"ffprobe"), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(d/r["file"])], stdout=subprocess.PIPE, universal_newlines=True).stdout or 0)-(r["source_end"]-r["source_start"])) > .6)) if y]
        print(r["file"], "GOOD" if not c else "PROBLEM: "+", ".join(c))
def words(slug):
    from faster_whisper import WhisperModel
    d = ROOT/slug; m = WhisperModel("small.en", device="cpu", compute_type="int8")
    for r in json.loads((d/"rec.json").read_text()):
        W = [[round(w.start, 2), round(w.end, 2), w.word.strip(), round(w.start+r["source_start"], 2)] for s in m.transcribe(str(d/r["file"]), word_timestamps=True, condition_on_previous_text=False)[0] for w in s.words]
        (d/(r["file"][:-4]+".words.json")).write_text(json.dumps(W)); print(r["file"], " ".join(w[2] for w in W))
if __name__ == "__main__":
    c = {"find": find, "record": record, "words": words}.get(sys.argv[1] if len(sys.argv) > 1 else "")
    c(*sys.argv[2:]) if c and len(sys.argv) > 2 else print(__doc__)
