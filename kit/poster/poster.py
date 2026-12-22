#!/usr/bin/env python3
"""poster.py : Dennis Cayne Live's own posting system (Instagram Reels + trial reels, YouTube Shorts, TikTok). Runs on the iMac, plain python3, nothing to install.

  python3 poster.py serve                     the page at http://localhost:8790 (Connect buttons + queue) and the poster that sends what is due
  python3 poster.py status                    which apps are connected (never prints a key)
  python3 poster.py add --video F --title T --caption C --to ig_trial,ig_reel,youtube,tiktok [--cover F] [--video-url U --cover-url U] [--at "2026-12-23 12:00"] [--checked]
  python3 poster.py list | ok ID | skip ID | send ID | test ID      (test = Instagram prepares the video without publishing it)

Rules (his answers, 2026-12-22): trial reels go out by themselves once --checked; everything else waits for his OK; at most 3 posts a day per app, 3 hours apart.
Official APIs only. Instagram: a token he makes for his own account (60 days, renewed by itself), video and cover are fetched from a public address. YouTube: Google sign-in, uploads are public
(rule change of 2 Nov 2026). TikTok: apps for one person are not allowed to post publicly, so the video lands in his TikTok inbox and he taps Post.
Keys live in keys.json next to this file, readable by his user only. They are never printed, logged or sent anywhere but to the app they belong to."""
import sys, os, json, time, hashlib, secrets, threading, argparse, datetime as dt, urllib.request, urllib.parse, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
H = Path(__file__).resolve().parent; D = Path(os.environ.get("POSTER_DATA", H)); PORT = int(os.environ.get("POSTER_PORT", 8790)); ME = f"http://localhost:{PORT}"
MAX_DAY, GAP_H, AUTO, OPEN = 3, 3, {"ig_trial"}, (9, 22)          # posts a day per app, hours between them, what may go without his OK, hours of the day
APP = dict(ig_trial="instagram", ig_reel="instagram", youtube="youtube", tiktok="tiktok"); LOCK = threading.RLock()
B = dict(ig="https://graph.instagram.com", g_auth="https://accounts.google.com/o/oauth2/v2/auth", g_token="https://oauth2.googleapis.com/token", yt="https://www.googleapis.com", t_auth="https://www.tiktok.com/v2/auth/authorize/", tt="https://open.tiktokapis.com")
B.update(json.loads(os.environ.get("POSTER_BASES", "{}")))        # tests point these at a stand-in
# ---- storage
def load(n, empty): p = D/n; return json.loads(p.read_text()) if p.exists() else empty
def save(n, v):
    p = D/n; t = D/(n+".new"); fd = os.open(str(t), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f: json.dump(v, f, indent=1)
    os.replace(str(t), str(p))
def keys(app, **new):
    with LOCK:
        k = load("keys.json", {})
        if new: k.setdefault(app, {}).update(new); save("keys.json", k)
        return dict(k.get(app, {}))
def forget(app):
    with LOCK: k = load("keys.json", {}); k.pop(app, None); save("keys.json", k)
# ---- web
class Fail(Exception): pass
def call(url, data=None, head=None, method=None, raw=False, timeout=120):
    """data: dict = form, bytes = as is, ("json", x) = JSON. Errors come back in plain words, with keys cut out"""
    h = dict(head or {})
    if isinstance(data, tuple): data = json.dumps(data[1]).encode(); h.setdefault("Content-Type", "application/json; charset=UTF-8")
    elif isinstance(data, dict): data = urllib.parse.urlencode(data).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h, method=method), timeout=timeout) as r: b = r.read(); return (r, b) if raw else json.loads(b or b"{}")
    except urllib.error.HTTPError as e:
        try: j = json.loads(e.read()); m = j.get("error_description") or (j["error"].get("message") if isinstance(j.get("error"), dict) else j.get("error")) or str(j)[:200]
        except Exception: m = e.reason
        raise Fail(f"{urllib.parse.urlsplit(url).netloc} said: {clean(m)} ({e.code})")
    except urllib.error.URLError as e: raise Fail(f"could not reach {urllib.parse.urlsplit(url).netloc}: {e.reason}")
def clean(m):
    m = str(m)
    for a in load("keys.json", {}).values():
        for v in a.values():
            if isinstance(v, str) and len(v) > 11: m = m.replace(v, "[key]")
    return m[:300]
q = urllib.parse.urlencode
# ---- Instagram
def ig_connect(token):
    token = "".join(token.split()); r = call(f"{B['ig']}/me?"+q(dict(fields="user_id,username,account_type", access_token=token))); r = r["data"][0] if r.get("data") else r
    if not r.get("user_id"): raise Fail("Instagram did not recognise that token")
    keys("instagram", token=token, id=str(r["user_id"]), name="@"+r["username"], made=time.time(), until=time.time()+60*86400)
def ig_token():
    k = keys("instagram")
    if not k.get("token"): raise Fail("Instagram is not connected yet")
    if k["until"]-time.time() < 40*86400 and time.time()-k["made"] > 86400:
        r = call(f"{B['ig']}/refresh_access_token?"+q(dict(grant_type="ig_refresh_token", access_token=k["token"]))); k = keys("instagram", token=r["access_token"], made=time.time(), until=time.time()+r.get("expires_in", 60*86400))
    return k
def ig_post(it, trial, publish=True):
    if not it.get("video_url"): raise Fail("Instagram needs a public address for the video (--video-url)")
    k = ig_token(); f = dict(media_type="REELS", video_url=it["video_url"], caption=it["caption"], access_token=k["token"])
    if it.get("cover_url"): f["cover_url"] = it["cover_url"]
    if trial: f["trial_params"] = json.dumps(dict(graduation_strategy="MANUAL"))
    c = call(f"{B['ig']}/{k['id']}/media", f)["id"]; end = time.time()+900
    while True:
        s = call(f"{B['ig']}/{c}?"+q(dict(fields="status_code,status", access_token=k["token"])))
        if s.get("status_code") == "FINISHED": break
        if s.get("status_code") in ("ERROR", "EXPIRED") or time.time() > end: raise Fail("Instagram could not prepare the video: "+clean(s.get("status") or s.get("status_code")))
        time.sleep(float(os.environ.get("POSTER_WAIT", 8)))
    if not publish: return "Instagram accepted the video (not published)"
    m = call(f"{B['ig']}/{k['id']}/media_publish", dict(creation_id=c, access_token=k["token"]))["id"]
    try: return call(f"{B['ig']}/{m}?"+q(dict(fields="permalink", access_token=k["token"]))).get("permalink", m)
    except Fail: return m
# ---- YouTube
SCOPE = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"; PENDING = {}
def yt_go():
    k = keys("youtube"); s = secrets.token_urlsafe(24); v = secrets.token_urlsafe(48); PENDING[s] = ("youtube", v); import base64
    ch = base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).decode().rstrip("=")
    return B["g_auth"]+"?"+q(dict(client_id=k["client"], redirect_uri=ME, response_type="code", scope=SCOPE, access_type="offline", prompt="consent", state=s, code_challenge=ch, code_challenge_method="S256"))
def yt_back(code, v):
    k = keys("youtube"); r = call(B["g_token"], dict(client_id=k["client"], client_secret=k["secret"], code=code, code_verifier=v, grant_type="authorization_code", redirect_uri=ME))
    c = call(f"{B['yt']}/youtube/v3/channels?part=snippet&mine=true", head={"Authorization": "Bearer "+r["access_token"]}).get("items") or []
    if not c: raise Fail("that Google account has no YouTube channel. Connect again and pick the channel itself")
    keys("youtube", refresh=r["refresh_token"], access=r["access_token"], until=time.time()+r["expires_in"]-120, name=c[0]["snippet"]["title"], made=time.time())
def yt_token():
    k = keys("youtube")
    if not k.get("refresh"): raise Fail("YouTube is not connected yet")
    if k["until"] < time.time(): r = call(B["g_token"], dict(client_id=k["client"], client_secret=k["secret"], refresh_token=k["refresh"], grant_type="refresh_token")); k = keys("youtube", access=r["access_token"], until=time.time()+r["expires_in"]-120)
    return k["access"]
def yt_post(it):
    t = yt_token(); a = {"Authorization": "Bearer "+t}; b = Path(it["video"]).read_bytes(); tags = [w[1:] for w in it["caption"].split() if w.startswith("#") and len(w) > 1][:15]
    meta = dict(snippet=dict(title=it["title"][:100], description=it["caption"], tags=tags, categoryId="10"), status=dict(privacyStatus="public", selfDeclaredMadeForKids=False))
    r, _ = call(f"{B['yt']}/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status", ("json", meta), {**a, "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(b))}, raw=True)
    vid = call(r.headers["Location"], b, {**a, "Content-Type": "video/mp4"}, "PUT", timeout=1800)["id"]; note = ""
    if it.get("cover"):
        for n in range(6):                                        # a Short takes its cover only after YouTube has worked through the video
            try: call(f"{B['yt']}/upload/youtube/v3/thumbnails/set?videoId={vid}", Path(it["cover"]).read_bytes(), {**a, "Content-Type": "image/jpeg"}, "POST"); note = ""; break
            except Fail as e: note = f" (cover not set: {e})"; time.sleep(float(os.environ.get("POSTER_WAIT", 30)))
    return f"https://youtube.com/shorts/{vid}"+note
# ---- TikTok
T_BACK = ME+"/back/tiktok/"
def tt_go():
    k = keys("tiktok"); s = secrets.token_urlsafe(24); v = secrets.token_urlsafe(48); PENDING[s] = ("tiktok", v)
    return B["t_auth"]+"?"+q(dict(client_key=k["client"], scope="user.info.basic,video.upload", response_type="code", redirect_uri=T_BACK, state=s, code_challenge=hashlib.sha256(v.encode()).hexdigest(), code_challenge_method="S256"))
def tt_store(r):
    if "access_token" not in r: raise Fail("TikTok said: "+clean(r.get("error_description") or r.get("error") or "no answer"))
    keys("tiktok", access=r["access_token"], refresh=r["refresh_token"], until=time.time()+r["expires_in"]-300, last=time.time()+r["refresh_expires_in"])
def tt_back(code, v):
    k = keys("tiktok"); tt_store(call(f"{B['tt']}/v2/oauth/token/", dict(client_key=k["client"], client_secret=k["secret"], code=code, grant_type="authorization_code", redirect_uri=T_BACK, code_verifier=v)))
    u = call(f"{B['tt']}/v2/user/info/?fields=display_name", head={"Authorization": "Bearer "+keys("tiktok")["access"]}); keys("tiktok", name=u["data"]["user"]["display_name"], made=time.time())
def tt_token():
    k = keys("tiktok")
    if not k.get("refresh"): raise Fail("TikTok is not connected yet")
    if k["until"] < time.time(): tt_store(call(f"{B['tt']}/v2/oauth/token/", dict(client_key=k["client"], client_secret=k["secret"], grant_type="refresh_token", refresh_token=k["refresh"]))); k = keys("tiktok")
    return k["access"]
def tt_post(it):
    b = Path(it["video"]).read_bytes(); n = len(b); M = 1 << 20; size = n if n <= 64*M else 32*M; parts = max(1, n//size)
    r = call(f"{B['tt']}/v2/post/publish/inbox/video/init/", ("json", dict(source_info=dict(source="FILE_UPLOAD", video_size=n, chunk_size=size, total_chunk_count=parts))), {"Authorization": "Bearer "+tt_token()})
    for i in range(parts):
        a = i*size; z = n if i == parts-1 else a+size; call(r["data"]["upload_url"], b[a:z], {"Content-Type": "video/mp4", "Content-Range": f"bytes {a}-{z-1}/{n}"}, "PUT", raw=True, timeout=1800)
    return "in your TikTok inbox: open TikTok, tap the notification, paste the caption, tap Post"
SEND = dict(ig_trial=lambda i: ig_post(i, True), ig_reel=lambda i: ig_post(i, False), youtube=yt_post, tiktok=tt_post)
# ---- queue
def items(): return load("queue.json", [])
def edit(i, **kw):
    with LOCK:
        L = items(); it = next((x for x in L if x["id"] == i), None)
        if not it: raise Fail(f"nothing in the queue is called {i}")
        it.update(kw); save("queue.json", L); return it
def add(video, title, caption, to, cover=None, video_url=None, cover_url=None, at=None, checked=False):
    out = []
    for t in to:
        if t not in APP: raise Fail(f"{t}? Use one of: {', '.join(APP)}")
        for p in (video, cover):
            if p and not Path(p).exists(): raise Fail(f"no such file: {p}")
        with LOCK: L = items(); it = dict(id=secrets.token_hex(3), to=t, video=str(video), title=title, caption=caption, cover=cover, video_url=video_url, cover_url=cover_url, at=at or time.time(), checked=checked, state="ready" if t in AUTO and checked else "waiting", added=time.time()); L.append(it); save("queue.json", L); out.append(it)
    return out
def send(i):
    with LOCK:
        it = next((x for x in items() if x["id"] == i), None)
        if not it: raise Fail(f"nothing in the queue is called {i}")
        if it["state"] in ("sending", "posted"): raise Fail("that one is already "+it["state"])
        edit(i, state="sending", began=time.time())
    try: r = SEND[it["to"]](it); return edit(i, state="posted", result=r, done=time.time())
    except Exception as e: return edit(i, state="failed", result=clean(e) if isinstance(e, Fail) else f"{type(e).__name__}: {clean(e)}", done=time.time())
def due(now=None):
    """the next post that may go out: approved, its time has come, at most 3 a day per app, 3 hours apart, between 9 and 22"""
    now = now or time.time(); L = items(); d = dt.datetime.fromtimestamp(now)
    if not OPEN[0] <= d.hour < OPEN[1]: return None
    for it in sorted(L, key=lambda x: x["at"]):
        if it["state"] != "ready" or it["at"] > now or not connected(APP[it["to"]]): continue
        past = [x.get("began", x.get("done", 0)) for x in L if x["state"] in ("posted", "sending") and APP[x["to"]] == APP[it["to"]]]
        if sum(dt.datetime.fromtimestamp(p).date() == d.date() for p in past) >= MAX_DAY or any(now-p < GAP_H*3600 for p in past): continue
        return it["id"]
def connected(a): k = keys(a); return bool(k.get("name") and (k.get("token") or k.get("refresh")))
def status(): return {a: dict(connected=connected(a), name=keys(a).get("name", ""), keys=bool(keys(a).get("client"))) for a in ("instagram", "youtube", "tiktok")}
def loop():
    while True:
        try:
            i = due()
            if i: send(i)
            if connected("instagram"): ig_token()
        except Exception as e: print(time.strftime("%F %T"), clean(e), flush=True)
        time.sleep(60)
# ---- page
KEY = secrets.token_urlsafe(24)
class Page(BaseHTTPRequestHandler):
    def log_message(self, *a): pass                               # addresses can hold sign-in codes: nothing is logged
    def out(self, code, body, kind="application/json", **h):
        b = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode(); self.send_response(code)
        for k, v in {"Content-Type": kind, "Content-Length": str(len(b)), "Cache-Control": "no-store", "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY", **h}.items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)
    def go(self, where): self.out(302, b"", **{"Location": where})
    def mine(self): return self.headers.get("Host") in (f"localhost:{PORT}", f"127.0.0.1:{PORT}")
    def do_GET(self):
        if not self.mine(): return self.out(403, {})
        u = urllib.parse.urlsplit(self.path); p = dict(urllib.parse.parse_qsl(u.query)); say = lambda **k: self.go("/?"+q(k))
        try:
            if p.get("state"):                                    # back from Google or TikTok
                app, v = PENDING.pop(p["state"], (None, None))
                if not app: return say(bad="That sign-in was too old. Press Connect again.")
                if not p.get("code"): return say(bad=f"The sign-in was stopped ({clean(p.get('error', 'no code'))}).")
                dict(youtube=yt_back, tiktok=tt_back)[app](p["code"], v); return say(ok=app)
            if u.path == "/": return self.out(200, (H/"page.html").read_text().replace("__KEY__", KEY), "text/html; charset=utf-8")
            if u.path == "/marker.ttf": return self.out(200, (H/"PermanentMarker-Regular.ttf").read_bytes(), "font/ttf")
            if u.path == "/state": return self.out(200, dict(apps=status(), queue=[{k: x.get(k) for k in ("id", "to", "title", "caption", "state", "result", "at", "done")} for x in items()][-40:], port=PORT))
            if u.path.startswith("/go/") and p.get("k") == KEY: return self.go(dict(youtube=yt_go, tiktok=tt_go)[u.path[4:]]())
            if u.path.startswith(("/video/", "/cover/")):
                it = next(x for x in items() if x["id"] == u.path.split("/")[2]); f = Path(it["video" if u.path[1] == "v" else "cover"] or "/none"); return self.file(f, "video/mp4" if u.path[1] == "v" else "image/jpeg")
            self.out(404, {})
        except Exception as e: say(bad=str(e) if isinstance(e, Fail) else "Something went wrong: "+clean(e))
    def file(self, f, kind):
        if not f.exists(): return self.out(404, {})
        n = f.stat().st_size; r = self.headers.get("Range", ""); a, z = 0, n-1
        if r.startswith("bytes="): x, y = r[6:].split(",")[0].split("-"); a, z = (int(x), int(y) if y else n-1) if x else (max(0, n-int(y)), n-1)
        z = min(z, n-1, a+(8 << 20)-1)
        with open(str(f), "rb") as h: h.seek(a); b = h.read(z-a+1)
        self.out(206 if r or z < n-1 else 200, b, kind, **{"Accept-Ranges": "bytes", "Content-Range": f"bytes {a}-{z}/{n}"})
    def do_POST(self):
        if not self.mine() or self.headers.get("X-Key") != KEY: return self.out(403, {})
        try:
            j = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 65536)) or b"{}"); a = self.path
            if a == "/instagram": ig_connect(j["token"])
            elif a in ("/youtube", "/tiktok"):
                c, s = ("".join(str(j.get(x, "")).split()) for x in ("client", "secret"))
                if len(c) < 8 or len(s) < 8: raise Fail("Both boxes need a code")
                keys(a[1:], client=c, secret=s)
            elif a == "/forget" and j["app"] in ("instagram", "youtube", "tiktok"): forget(j["app"])
            elif a == "/ok": edit(j["id"], state="ready")
            elif a == "/skip": edit(j["id"], state="skipped")
            elif a == "/now": threading.Thread(target=send, args=(j["id"],), daemon=True).start()
            else: return self.out(404, {})
            self.out(200, dict(ok=True))
        except Exception as e: self.out(400, dict(bad=str(e) if isinstance(e, Fail) else "That did not work: "+clean(e)))
def main():
    a = argparse.ArgumentParser(); a.add_argument("do", choices="serve status add list ok skip send test".split()); a.add_argument("id", nargs="?")
    for n in ("video", "title", "caption", "to", "cover", "video-url", "cover-url", "at"): a.add_argument("--"+n)
    a.add_argument("--checked", action="store_true"); x = a.parse_args(); show = lambda i: print(i["id"], i["to"], i["state"], "|", i["title"], "|", i.get("result", ""))
    try:
        if x.do == "serve": threading.Thread(target=loop, daemon=True).start(); print("open", ME, flush=True); ThreadingHTTPServer(("127.0.0.1", PORT), Page).serve_forever()
        elif x.do == "status":
            for k, v in status().items(): print(f"{k:10s}", "connected as "+v["name"] if v["connected"] else "not connected")
        elif x.do == "add": [show(i) for i in add(x.video, x.title, x.caption, x.to.split(","), x.cover, x.video_url, x.cover_url, dt.datetime.strptime(x.at, "%Y-%m-%d %H:%M").timestamp() if x.at else None, x.checked)]
        elif x.do == "list": [show(i) for i in items()]
        elif x.do in ("ok", "skip"): show(edit(x.id, state="ready" if x.do == "ok" else "skipped"))
        elif x.do == "send": show(send(x.id))
        elif x.do == "test": print(ig_post(next(i for i in items() if i["id"] == x.id), True, publish=False))
    except Fail as e: sys.exit(str(e))
if __name__ == "__main__": main()
