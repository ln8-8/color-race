"""yt-viral for this channel: what works in the niche, ranked by each video's multiple over its OWN channel's median
(views / median views of that channel's recent uploads) - the youtube-agent-skill method (tools/ytskill/swipe.py).

Runs in the viral-scan workflow with the channel's YouTube API credentials (public data only, ~500 quota units).
Writes data/viral.json (the collected list) and data/viral.md (the ranked report)."""
import datetime as dt
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # the repo root (upload.py)
from upload import youtube  # noqa: E402

QUERIES = ["country marble race", "countryballs race", "country elimination race", "countries marble run",
           "which country wins race", "country balls olympics"]


def main():
    yt = youtube()
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=120)).strftime("%Y-%m-%dT%H:%M:%SZ")
    channels = {}
    for q in QUERIES:
        r = yt.search().list(part="snippet", q=q, type="video", order="viewCount", publishedAfter=since,
                             maxResults=25).execute()
        for it in r.get("items", []):
            channels.setdefault(it["snippet"]["channelId"], it["snippet"]["channelTitle"])
    me = yt.channels().list(part="id", mine=True).execute()["items"][0]["id"]
    channels.pop(me, None)
    collected = []
    for cid, cname in list(channels.items())[:30]:
        ch = yt.channels().list(part="contentDetails", id=cid).execute().get("items", [])
        if not ch:
            continue
        up = ch[0]["contentDetails"]["relatedPlaylists"]["uploads"]
        items = yt.playlistItems().list(part="contentDetails", playlistId=up, maxResults=20).execute().get("items", [])
        ids = [i["contentDetails"]["videoId"] for i in items]
        if len(ids) < 4:
            continue
        vs = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute().get("items", [])
        for v in vs:
            d = v["contentDetails"]["duration"]
            secs = 0
            for num, unit in __import__("re").findall(r"(\d+)([HMS])", d):
                secs += int(num) * {"H": 3600, "M": 60, "S": 1}[unit]
            collected.append({"channel": cname, "title": v["snippet"]["title"],
                              "views": int(v["statistics"].get("viewCount", 0)),
                              "url": f"https://youtube.com/watch?v={v['id']}", "duration": secs,
                              "published": v["snippet"]["publishedAt"][:10]})
    os.makedirs("data", exist_ok=True)
    json.dump(collected, open("data/viral.json", "w"), indent=1, ensure_ascii=False)
    out = subprocess.run([sys.executable, "tools/ytskill/swipe.py", "data/viral.json", "--min", "2.0"],
                         capture_output=True, text=True)
    report = f"# Niche scan {dt.date.today()} ({len(collected)} videos from {len(channels)} channels)\n\n```\n{out.stdout}{out.stderr}```\n"
    open("data/viral.md", "w").write(report)
    print(report[:4000])


if __name__ == "__main__":
    main()
