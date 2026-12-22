"""Engagement agent (runs every few hours):
  1. refreshes views / likes / comments (+ retention from YouTube Analytics) for recent videos
  2. replies to new comments on recent videos, using that video's race results
  3. writes data/report.md
Stays inside the daily YouTube quota and always keeps enough for tomorrow's uploads.

Env: YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN, QUOTA_UNITS (default 10000),
     MAX_REPLIES (per run, default 25), REPLY ("0" = don't reply, only read stats)
"""
import datetime as dt
import os
import random
import sys

import brain
import cup
import entrants


def main():
    if not os.environ.get("YT_REFRESH_TOKEN"):
        print("no YouTube token configured - nothing to do")
        return
    import upload as yt

    videos, state = brain.load_videos(), brain.load_state()
    by_id = {v["video_id"]: v for v in videos if v.get("video_id")}
    now = dt.datetime.now(dt.timezone.utc)
    print(f"budget at start: {brain.engage_budget(state)} units")

    # --- discover uploads (also picks up videos made before the agent had memory)
    me, uploads_pl = yt.my_channel()
    brain.spend(state, 1)
    for vid, pub in yt.recent_uploads(uploads_pl, 50):
        if vid not in by_id:
            v = {"video_id": vid, "kind": "unknown", "published": pub or now.isoformat()}
            videos.append(v)
            by_id[vid] = v
    brain.spend(state, 1)

    # --- stats for videos from the last 30 days
    def age_days(v):
        try:
            return (now - dt.datetime.fromisoformat(v["published"].replace("Z", "+00:00"))).total_seconds() / 86400
        except Exception:
            return 999
    recent = [v for v in videos if age_days(v) <= 30]
    ids = [v["video_id"] for v in recent]
    stats = yt.video_stats(ids)
    brain.spend(state, max(1, (len(ids) + 49) // 50))
    for vid, s in stats.items():
        by_id[vid]["stats"] = {k: s[k] for k in ("views", "likes", "comments")}
        by_id[vid].setdefault("title", s["title"])
        if s.get("published"):
            by_id[vid]["published"] = s["published"]
        if by_id[vid].get("kind") == "unknown":
            by_id[vid]["kind"] = "short" if "#shorts" in s["title"].lower() else "long"
    for vid, r in yt.retention(ids).items():      # separate Analytics quota
        if vid in by_id:
            by_id[vid]["retention"] = r

    # --- subscribers and progress to monetization (one row per day, shown on top of data/report.md)
    try:
        ch = yt.channel_stats()
        brain.spend(state, 1)
        days = state.setdefault("channel", {})
        days[now.date().isoformat()] = {**ch, **({"watch90": w} if (w := yt.watch_time_90()) else {})}
        for old in sorted(days)[:-120]:
            del days[old]
        print("channel:", ch)
    except Exception as e:  # noqa: BLE001 - never stop the comment replies for this
        print("channel stats failed:", str(e)[:150])

    # --- once a video is public: first comment ("which country did you pick?") + add it to its playlist.
    # (YouTube refuses comments on scheduled/private videos, so daily.py can't always do this at upload time.)
    for v in [v for v in recent if age_days(v) <= 7 and v.get("video_id") in stats and v.get("format") == "factory"]:
        if age_days(v) < 0 or brain.engage_budget(state) < 200:
            continue
        if not v.get("starter"):
            try:
                yt.post_comment(v["video_id"], "Who's your pick? 👇 Comment BEFORE the end — and comment your country to race with your name in YOUR RACE!"
                                if (v.get("cup") or {}).get("mode") == "olympics" else
                                "Which country are you supporting in the World Cup? 👇 Standings after every round!"
                                if v.get("cup") else "Which country did you pick? 👇 Comment it before level 1 ends!")
                v["starter"] = True
                brain.spend(state, 50)
            except Exception as e:  # noqa: BLE001
                print("starter comment failed:", str(e)[:150])
        if not v.get("playlist"):
            try:
                yt.add_to_playlist(v["video_id"], "Country Marble Races 🌍 Shorts" if v.get("kind") != "long"
                                   else "Every Country in the World 🌍 Full Races", state)
                v["playlist"] = True
                brain.spend(state, 100)
            except Exception as e:  # noqa: BLE001
                print("playlist failed:", str(e)[:150])

    # --- reply to new comments (newest videos first)
    replied = set(state["replied"])
    n, max_replies = 0, int(os.environ.get("MAX_REPLIES", "25"))
    rng = random.Random(now.timestamp())
    if os.environ.get("REPLY", "1") != "0":
        for v in sorted([v for v in recent if age_days(v) <= 7 and (v.get("stats") or {}).get("comments", 1) > 0],
                        key=age_days):
            if brain.engage_budget(state) < 60 or n >= max_replies:
                break
            threads = yt.comment_threads(v["video_id"])
            brain.spend(state, 1)
            for th in threads:
                top = th["snippet"]["topLevelComment"]
                cid, sn = top["id"], top["snippet"]
                if cid in replied or sn.get("authorChannelId", {}).get("value") == me:
                    continue
                if any(c["snippet"].get("authorChannelId", {}).get("value") == me for c in th.get("replies", {}).get("comments", [])):
                    replied.add(cid)
                    continue
                text = brain.make_reply(sn.get("textDisplay", ""), v, rng)
                cc = entrants.add_from_comment(state, sn.get("authorChannelId", {}).get("value"),
                                               sn.get("authorDisplayName", ""), sn.get("textOriginal") or sn.get("textDisplay", ""),
                                               v["video_id"])
                if cc:                                   # the viewer is in tomorrow's "YOUR race"
                    text = rng.choice([f"You're in! 🎉 {cup.flag(cc)} {cup.nice(cc)} races in tomorrow's YOUR RACE Short with your name on it!",
                                       f"Done ✅ Your {cup.flag(cc)} ball is in the next YOUR RACE — come back and see if you win!",
                                       f"Added! {cup.flag(cc)} Look for your name on the {cup.nice(cc)} ball in tomorrow's race 👀"])
                    print(f"entrant: {cc} from {v['video_id']}")
                replied.add(cid)
                if not text:
                    continue
                if brain.engage_budget(state) < 60 or n >= max_replies:
                    break
                try:
                    yt.reply(cid, text)
                    brain.spend(state, 50)
                    n += 1
                    print(f"replied on {v['video_id']}: {text}")
                except Exception as e:
                    print("reply failed:", str(e)[:200])
    state["replied"] = list(replied)

    brain.save_videos(videos)
    brain.save_state(state)
    brain.write_report(videos, state)
    print(f"done: {len(stats)} videos updated, {n} replies, budget left {brain.engage_budget(state)} units")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("engage failed:", e)
        sys.exit(1)
