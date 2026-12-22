import json, subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); os.chdir(H); P = json.loads(open("plan.json").read().replace("@D", sys.argv[1]).replace("@T", os.path.expanduser("~/dcl-tools"))); F = os.path.expanduser("~/dcl-tools/ffmpeg")
def run(c):
    r = subprocess.run(c, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    if r.returncode: print(" ".join(c)[:300], r.stderr[-700:]); os._exit(1)
def level(s, d, goal=-11.5, ride=.8):
    """rides the volume so whispered and shouted clips end up equally loud (a shout stays a little louder): gain drawn as points every 0.1 s"""
    import numpy as np
    x = np.frombuffer(subprocess.run([F, "-v", "error", "-ss", "%.4f" % s["ass_"], "-t", "%.4f" % d, "-i", s["src"], "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], stdout=subprocess.PIPE).stdout, np.float32); q = 640; e = np.array([20*np.log10(x[i:i+q].std()+1e-5) for i in range(0, len(x)-q+1, q)])
    top = np.percentile(e, 90); on = e > max(top-22, -52); L = np.interp(np.arange(len(e)), np.flatnonzero(on), e[on]); hold = np.array([L[max(0, i-4):i+5].max() for i in range(len(L))]); w = np.hanning(9); w /= w.sum(); hold = np.convolve(np.pad(hold, 4, mode="edge"), w, "valid"); g = np.clip(ride*(goal-hold)+(1-ride)*(goal-top), -14, 24)
    t = np.arange(len(g))*q/16000+.02; k = np.arange(0, d+.1, .1); v = 10**(np.interp(k, t, g)/20)
    return "'"+"+".join("between(t,%.1f,%.4f)*(%.4f+%.4f*(t-%.1f))" % (a, a+.0999, v[i], (v[i+1]-v[i])*10, a) for i, a in enumerate(k[:-1]))+"'"
def seg(kv):
    k, s = kv; d = s["d"]; v = "[0:v]" + ("trim=end_frame=1,loop=loop=-1:size=1:start=0,setpts=N/30/TB," if s.get("still") else "") + "fps=30,crop=%s,scale=%s,setsar=1%s" % (s["crop"], "1080:608:flags=lanczos", ",unsharp=5:5:0.6" if s["sharp"] else "")
    if s["split"]:
        v = "[0:v]fps=30,crop=360:405:%d:%s,scale=540:608:flags=lanczos,setsar=1[r];[2:v]scale=540:608:force_original_aspect_ratio=increase,crop=540:608:(iw-540)/2:(ih-608)*0.12,fps=30,setsar=1[l];[l][r]hstack" % (s["hx"], s["crop"].split(":")[3])
    c = [F, "-v", "error", "-y", "-ss", "%.4f" % s["ss"], "-t", "%.4f" % (d+.5), "-i", s.get("vsrc", s["src"]), "-ss", "%.4f" % s["ass_"], "-t", "%.4f" % d, "-i", s["src"]] + (["-loop", "1", "-i", s["split"]] if s["split"] else [])
    run(c + ["-filter_complex", v + "[v];[1:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,volume=%s:eval=frame,alimiter=limit=0.89,apad,atrim=0:%.4f,afade=t=in:d=0.008,afade=t=out:st=%.4f:d=0.008[a]" % (level(s, d) if s["gain"] == "auto" else "%.1fdB" % s["gain"], d, d-.008), "-map", "[v]", "-map", "[a]", "-frames:v", str(round(d*30)), "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", "s%02d.mov" % k])
with ThreadPoolExecutor(3) as e: list(e.map(seg, enumerate(P["segs"])))
n = len(P["segs"]); inp = sum([["-i", "s%02d.mov" % k] for k in range(n)], []); mu = P.get("music")
if mu:                                                       # the beat has to know when he talks, so the voice track is made first
    run([F, "-v", "error", "-y"]+inp+["-filter_complex", "".join("[%d:a]" % k for k in range(n))+"concat=n=%d:v=0:a=1[a]" % n, "-map", "[a]", "-ar", "16000", "-ac", "1", "voice.wav"])
    import kit_music; kit_music.make(P, "voice.wav", "music.wav")
sound = "[m0][%d:a]%samix=inputs=%d:duration=first:normalize=0" % (n+2, "[mu]" if mu else "", 3 if mu else 2); pre = "[%d:a]aresample=48000,volume=6dB[mu];" % (n+4) if mu else ""
extra = ["-i", "music.wav"] if mu else []; finish = "alimiter=limit=0.95,loudnorm=I=-14:TP=-1.5:LRA=11"
if mu:                                                       # one fixed gain, so the build-up stays a build-up
    r = subprocess.run([F, "-nostats"]+inp+["-i", "fxc.mp4", "-i", "title.png", "-i", "sfx.flac", "-i", "fxm.mp4"]+extra+["-filter_complex", "".join("[%d:a]" % k for k in range(n))+"concat=n=%d:v=0:a=1[m0];" % n+pre+sound+",alimiter=limit=0.8:level=0:attack=3:release=60,ebur128[a]", "-map", "[a]", "-f", "null", "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True).stderr
    I = float(r[r.rindex("I:")+2:].split()[0]); finish = "volume=%.2fdB,alimiter=limit=0.82:level=0:attack=3:release=60,aresample=48000" % (P.get("lufs", -14)-I+P.get("lift", .4)); print("mix was", I)
f = "".join("[%d:v][%d:a]" % (k, k) for k in range(n)) + "concat=n=%d:v=1:a=1[c][m];[m]asplit[m0][stem];[%d:v]format=gray[mk];[%d:v]format=rgb24[fc];[fc][mk]alphamerge[fx];[c][fx]overlay=0:0:format=auto,pad=1080:1920:0:656:black[p];[p][%d:v]overlay=(W-w)/2:330,ass=cap.ass:fontsdir=.[v];" % (n, n+3, n, n+1) + pre + sound + "," + finish + "[a]"
run([F, "-v", "error", "-y"] + inp + ["-i", "fxc.mp4", "-i", "title.png", "-i", "sfx.flac", "-i", "fxm.mp4"] + extra + ["-filter_complex", f, "-map", "[v]", "-map", "[a]", "-r", "30", "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", P["out"], "-map", "[stem]", "-ar", "16000", "-ac", "1", "voice.wav"])
print("done", P["out"], "%.1f s" % P["T"])
