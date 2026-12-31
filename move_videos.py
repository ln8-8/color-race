"""Moves videos that are scheduled but not public yet: python move_videos.py ID=2026-12-23T15:00:00Z [ID=time ...]
ID=private keeps the video but takes it off the schedule, so that a new version of the same film can be uploaded.
The move-videos workflow runs it."""
import datetime as dt
import sys

import brain
from upload import move, unschedule


def main(args):
    plan = []
    for a in args:
        vid, at = a.split("=", 1)
        if at != "private" and dt.datetime.fromisoformat(at.replace("Z", "+00:00")) < dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=20):
            sys.exit(f"{a}: the new time must be in the future")
        plan.append((vid, at))
    videos = brain.load_videos()
    bad = 0
    for vid, at in plan:
        try:
            was, now = unschedule(vid) if at == "private" else move(vid, at)
        except Exception as e:                              # noqa: BLE001 - move the others anyway
            print(f"{vid}: NOT moved: {e}")
            bad = 1
            continue
        print(f"{vid}: {was} -> {now}")
        for v in videos:
            if v.get("video_id") == vid:
                v["published"] = at
    old = {vid for vid, at in plan if at == "private"}
    if not bad:
        videos = [v for v in videos if v.get("video_id") not in old]          # forget it: the film may be uploaded again
    brain.save_videos(videos)
    sys.exit(bad)


if __name__ == "__main__":
    main(sys.argv[1:])
