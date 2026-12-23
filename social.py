"""Posts the day's Short to Instagram Reels, with an end card that sends people to YouTube.

Uses the Instagram API with Unified Login (key starts with EAA) or the older Instagram Login (key starts with IG): no Facebook Page. Instagram fetches the video from a public link, so the
social workflow puts the file on the temporary branch `reels` first and removes it afterwards.
  python social.py prepare social reels      -> makes reels/<name>.mp4 for every Short that is due and not posted yet
  python social.py post reels                -> posts them (each one once; remembered in data/state.json "instagram")
  python social.py check                     -> only tests the key and prints the account name
Secret (GitHub -> Settings -> Secrets and variables -> Actions): IG_TOKEN = the key from the Meta app, use case Instagram,
"API setup with Unified login" -> Generate access tokens (instagram_basic + instagram_content_publish)."""
import datetime as dt
import glob
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import brain

VER = "v23.0"
TAGS = "#countryballs #marblerace #countries #flags #reels"
HERE = os.path.dirname(os.path.abspath(__file__))


def unified():
    return os.environ["IG_TOKEN"].strip().startswith("EAA")


def call(method, path, **params):
    """One API call. Error texts never contain the key (this log is public)."""
    token = os.environ["IG_TOKEN"].strip()
    data = urllib.parse.urlencode({**params, "access_token": token})
    url = f"https://graph.{'facebook' if unified() else 'instagram'}.com/{path}" + (f"?{data}" if method == "GET" else "")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data.encode() if method == "POST" else None, method=method), timeout=90) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            err = json.load(e).get("error", {})
            msg = f"{err.get('message', '')} (code {err.get('code')}, {err.get('error_subcode', '-')})"
        except Exception:                                   # noqa: BLE001
            msg = "no details"
        raise RuntimeError(f"Instagram {e.code}: {msg}".replace(token, "***")) from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"Instagram not reachable: {type(e.reason).__name__}") from None


def account():
    if unified():                                           # here /me is the app's own user, not the Instagram account
        got = call("GET", f"{VER}/me/assigned_instagram_accounts", fields="id,username").get("data", [])
        if len(got) != 1:
            raise RuntimeError(f"the key must belong to exactly one Instagram account, it has {len(got)}")
        return str(got[0]["id"]), got[0].get("username", "?")
    me = call("GET", f"{VER}/me", fields="user_id,username")
    me = me["data"][0] if isinstance(me.get("data"), list) else me
    return str(me.get("user_id") or me["id"]), me.get("username", "?")


def due_shorts(root, state, now):
    done, todo = state.get("instagram", {}), []
    for log in sorted(glob.glob(os.path.join(root, "**", "log.json"), recursive=True)):
        for e in json.load(open(log)):
            if e.get("kind") != "short" or not e.get("file") or not e.get("video_id") or e["video_id"] in done:
                continue
            at = e.get("publish_at") or "now"
            path = os.path.join(os.path.dirname(log), os.path.basename(e["file"]))
            if os.path.exists(path) and (at == "now" or dt.datetime.fromisoformat(at.replace("Z", "+00:00")) <= now):
                todo.append((path, e))
    return todo[-2:]                                         # never a flood


def end_card(out):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (1080, 1920), (18, 12, 44))
    d = ImageDraw.Draw(im)
    for k in range(960):
        d.line([(0, k * 2), (1080, k * 2)], fill=(18 + k // 16, 12 + k // 40, 44 + k // 9), width=2)
    font = os.path.join(HERE, "assets", "font.otf")

    def line(y, text, size, col):
        f = ImageFont.truetype(font, size)
        while d.textlength(text, font=f) > 960:
            size -= 4
            f = ImageFont.truetype(font, size)
        d.text((540, y), text, font=f, fill=col, anchor="mm", stroke_width=10, stroke_fill=(10, 8, 20))
    line(560, "WANT MORE?", 150, (255, 226, 31))
    line(730, "10-MINUTE RACES", 110, (255, 255, 255))
    d.rounded_rectangle([330, 850, 750, 1145], 74, fill=(240, 32, 32), outline=(10, 8, 20), width=12)
    d.polygon([(480, 915), (480, 1080), (625, 998)], fill=(255, 255, 255))
    line(1260, "ON YOUTUBE", 150, (255, 255, 255))
    line(1420, "LAST ONE WINS", 92, (120, 240, 255))
    line(1570, "LINK IN BIO", 110, (255, 226, 31))
    im.save(out)


def prepare(root, out):
    os.makedirs(out, exist_ok=True)
    state = brain.load_state()
    items = []
    card = os.path.join(out, "card.png")
    end_card(card)
    for path, e in due_shorts(root, state, dt.datetime.now(dt.timezone.utc)):
        name = e["video_id"] + ".mp4"
        f = "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p"
        subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-loop", "1", "-t", "3", "-i", card,
                               "-f", "lavfi", "-t", "3", "-i", "anullsrc=r=48000:cl=stereo", "-filter_complex",
                               f"[0:v]{f}[a];[1:v]{f}[b];[0:a]aresample=48000,aformat=channel_layouts=stereo[s];[a][s][b][2:a]concat=n=2:v=1:a=1[v][o]",
                               "-map", "[v]", "-map", "[o]", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "9M", "-bufsize", "14M",
                               "-g", "60", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-movflags", "+faststart", os.path.join(out, name)])
        items.append({"file": name, "video_id": e["video_id"], "caption": caption(e)})
    os.remove(card)
    json.dump(items, open(os.path.join(out, "items.json"), "w"), indent=1, ensure_ascii=False)
    print(f"== {len(items)} Reel(s) ready")


def caption(e):
    title = e["title"].replace("#shorts", "").strip()
    return "\n".join([title, "", "Which country are you cheering for? Comment it 👇", "", "▶️ 10-minute races on YouTube: Last One Wins (link in bio)", "", TAGS])


def publish(user, url, text):
    """Instagram fetches the file, then it is published. Returns the post id."""
    c = call("POST", f"{VER}/{user}/media", media_type="REELS", video_url=url, caption=text, share_to_feed="true")["id"]
    for _ in range(60):
        st = call("GET", f"{VER}/{c}", fields="status_code,status")
        if st.get("status_code") == "FINISHED":
            return call("POST", f"{VER}/{user}/media_publish", creation_id=c)["id"]
        if st.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram could not use the video: {st.get('status')}")
        time.sleep(6)
    raise RuntimeError("Instagram needed too long to process the video")


def post(folder):
    items = json.load(open(os.path.join(folder, "items.json")))
    if not items:
        return 0
    base = os.environ["REELS_URL"].rstrip("/")
    user, name = account()
    print(f"posting to @{name}")
    state, bad = brain.load_state(), 0
    done = state.setdefault("instagram", {})
    for it in items:
        if it["video_id"] in done:
            continue
        try:
            done[it["video_id"]] = publish(user, f"{base}/{it['file']}", it["caption"])
            print(f"   {it['video_id']}: posted")
        except Exception as e:                              # noqa: BLE001 - try the next one
            bad += 1
            print(f"!! {it['video_id']}: {str(e)[:300]}")
        brain.save_state(state)
    return bad


def keep_alive():
    """The key lasts 60 days; asking for a refresh prolongs it. If Instagram hands out a different key, the owner must save it."""
    if unified():
        return                                              # its lifetime is chosen when the key is made (never expires)
    try:
        r = call("GET", "refresh_access_token", grant_type="ig_refresh_token")
        same = r.get("access_token") == os.environ["IG_TOKEN"].strip()
        print(f"key {'prolonged' if same else 'answered with a new one: make a new key and save it as IG_TOKEN'}, {r.get('expires_in', 0) // 86400} days")
    except RuntimeError as e:
        print("key not prolonged this time:", e)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "prepare":
        prepare(sys.argv[2], sys.argv[3])
    elif cmd == "post":
        failed = post(sys.argv[2])
        keep_alive()
        sys.exit(1 if failed else 0)
    else:
        print("connected to @" + account()[1])
