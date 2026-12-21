"""Uploads a finished film from films/<name>/ to YouTube (scheduled), using films/<name>/youtube.json.
The upload-film workflow runs it: python upload_film.py <name>. A film is uploaded only once (remembered in data/videos.json)."""
import datetime as dt
import json
import os
import sys

import brain
from upload import set_thumbnail, upload


def main(name):
    folder = os.path.join("films", name)
    meta = json.load(open(os.path.join(folder, "youtube.json")))
    videos = brain.load_videos()
    if any(v.get("source_file") == f"films/{name}" for v in videos):
        print(f"{name}: already uploaded - nothing to do")
        return
    at = meta.get("publish_at")
    now = dt.datetime.now(dt.timezone.utc)
    if at and dt.datetime.fromisoformat(at.replace("Z", "+00:00")) <= now + dt.timedelta(minutes=20):
        at = None                                          # time already passed: publish now
    vid = upload(os.path.join(folder, meta["file"]), meta["title"], meta["description"], meta.get("tags", []), at)
    if meta.get("thumbnail"):                              # long films: a custom 1280x720 thumbnail
        try:
            set_thumbnail(vid, os.path.join(folder, meta["thumbnail"]))
        except Exception as e:                             # noqa: BLE001 - the video is up; a thumbnail is a bonus
            print(f"thumbnail not set: {e}")
    videos.append({"video_id": vid, "kind": meta.get("kind", "short"), "title": meta["title"], "format": "film",
                   "style": "film", "published": at or now.isoformat(), "source_file": f"films/{name}"})
    brain.save_videos(videos)
    print(f"{name}: uploaded https://youtube.com/watch?v={vid}" + (f" (scheduled {at})" if at else " (public now)"))


if __name__ == "__main__":
    main(sys.argv[1])
