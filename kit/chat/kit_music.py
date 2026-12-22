"""kit_music.py : runs on the iMac next to plan.json. Makes music.wav = the beat bed under the talking (filter + level drawn as points, turned down while he speaks) and then the finished song.
plan["music"] = dict(beat="beat.npy path", master="m.npy path", song_db, bed=[dict(t0, t1, pos, pts=[[t, dB, low-cut Hz, high-cut Hz], ...])], song=[dict(t, m, d, fill=[[a, b], ...])]); fill = stretches (seconds inside the piece) where the clean beat replaces the master (hides half words at a cut)."""
import json, os, wave, numpy as np
SR = 44100; NF = 2048; H = 512; W = np.sqrt(np.hanning(NF+1)[:NF]); f = np.fft.rfftfreq(NF, 1/SR)
def make(P, voice, out):
    m = P["music"]; ex = lambda p: os.path.expanduser(p); beat = np.load(ex(m["beat"])).astype(np.float64); M = np.load(ex(m["master"])); n = int(P["T"]*SR); y = np.zeros((n+SR, 2)); L = len(beat)
    w = wave.open(voice); v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float)/32768; vr = w.getframerate(); q = vr//50
    e = np.array([v[i:i+q].std() for i in range(0, len(v)-q, q)]); on = (e > .02).astype(float); s = 0; env = []
    for k in range(len(on)): tgt = max(on[k:k+4].max(), on[k]); s += (tgt-s)*(.35 if tgt > s else .07); env.append(s)      # quick down just before a word, slow back up
    for b in m["bed"]:
        a, z = int(b["t0"]*SR), int(b["t1"]*SR); i = (np.arange(-NF, z-a+NF)+int(round(b["pos"]*SR))) % L; x = beat[i]; o = np.zeros_like(x); g = np.zeros(len(x)); p = np.array(b["pts"], float)
        for k in range((len(x)-NF)//H+1):
            t = b["t0"]+(k*H-NF/2)/SR; db = np.interp(t, p[:, 0], p[:, 1]); hp = np.exp(np.interp(t, p[:, 0], np.log(p[:, 2]))); lp = np.exp(np.interp(t, p[:, 0], np.log(p[:, 3]))); db -= m.get("duck", 4)*np.interp(t*50, np.arange(len(env)), env)
            c = 10**(db/20)/np.sqrt(1+(hp/np.maximum(f, 1))**6)/np.sqrt(1+(f/lp)**6); j = slice(k*H, k*H+NF); o[j] += np.fft.irfft(np.fft.rfft(x[j]*W[:, None], axis=0)*c[:, None], NF, axis=0)*W[:, None]; g[j] += W*W
        o = (o/np.maximum(g, 1e-3)[:, None])[NF:NF+z-a]; r = int(.012*SR); o[:r] *= np.linspace(0, 1, r)[:, None]; r = int(.03*SR); o[-r:] *= np.linspace(1, 0, r)[:, None]; y[a:z] += o
    r = int(.012*SR); G = 10**(m["song_db"]/20)
    for k, b in enumerate(m["song"]):
        a = int(round(b["t"]*SR)); d = int(round(b["d"]*SR)); s0 = int(round(b["m"]*SR)); x = M[s0:s0+d].astype(np.float64).copy(); u = np.zeros(d)
        for c0, c1 in b.get("fill", []): u[int(c0*SR):int(c1*SR)] = 1
        u = np.convolve(np.pad(u, r, mode="edge"), np.ones(r)/r, "same")[r:-r][:, None]; x = x*(1-u)+beat[(s0-int(round(16*SR))+np.arange(d)) % L]*u
        c = 220; x[:c] *= np.linspace(0 if k else .3, 1, c)[:, None]; x[-c:] *= np.linspace(1, 0, c)[:, None]; y[a:a+d] += x*G
    y = y[:n]; o = wave.open(out, "wb"); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(y*.5, -1, 1)*32767).astype(np.int16).tobytes()); o.close()      # saved 6 dB low, render.py puts it back
