"""Posts today's Shorts to Instagram Reels and Facebook Reels (Meta Graph API).

The social workflow downloads the latest daily run's Artifacts into ./social and runs this script at each Short's
publish time (the daily-timer starts it). Every Short whose YouTube publish time has passed is posted once to each
platform; what was posted is remembered in data/state.json ("social").

Secrets (GitHub -> Settings -> Secrets and variables -> Actions):
  Instagram only (no Facebook Page needed - "Instagram API with Instagram Login"):
    IG_TOKEN      long-lived Instagram user access token (instagram_business_basic, instagram_business_content_publish)
    IG_USER_ID    the Instagram professional account id
  Facebook Page (+ Instagram linked to it) - optional:
    META_TOKEN    long-lived Facebook PAGE access token; FB_PAGE_ID the Page id
"""
import datetime as dt
import glob
import json
import os
import sys
import time

import requests

import brain

GRAPH = "https://graph.facebook.com/v21.0"
IG_GRAPH = "https://graph.instagram.com/v21.0"      # Instagram Login tokens (no Facebook Page)
HASHTAGS = "#countryballs #marblerace #countries #worldcup #flags #reels"


def _check(r):
    try:
        data = r.json()
    except ValueError:
        data = {"raw": r.text[:300]}
    if r.status_code >= 400 or (isinstance(data, dict) and data.get("error")):
        raise RuntimeError(f"Meta API {r.status_code}: {json.dumps(data)[:400]}")
    return data


def _upload_bytes(url, token, path):
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        r = requests.post(url, data=fh, timeout=600, headers={
            "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)})
    return _check(r)


def post_instagram(ig_user, token, path, caption, graph=GRAPH):
    """Reels via resumable upload: create container, upload the file, wait until processed, publish."""
    GRAPH = graph                                        # noqa: N806
    c = _check(requests.post(f"{GRAPH}/{ig_user}/media", timeout=60, data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption, "share_to_feed": "true",
        "access_token": token}))
    _upload_bytes(c["uri"], token, path)
    for _ in range(60):                                  # up to ~5 min of processing
        st = _check(requests.get(f"{GRAPH}/{c['id']}", timeout=60,
                                 params={"fields": "status_code,status", "access_token": token}))
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram could not process the video: {st}")
        time.sleep(5)
    else:
        raise RuntimeError("Instagram processing timed out")
    pub = _check(requests.post(f"{GRAPH}/{ig_user}/media_publish", timeout=60,
                               data={"creation_id": c["id"], "access_token": token}))
    return pub["id"]


def post_facebook(page, token, path, caption):
    """Facebook Reels: start, upload the file, finish (published right away)."""
    s = _check(requests.post(f"{GRAPH}/{page}/video_reels", timeout=60,
                             data={"upload_phase": "start", "access_token": token}))
    _upload_bytes(s["upload_url"], token, path)
    _check(requests.post(f"{GRAPH}/{page}/video_reels", timeout=60, data={
        "upload_phase": "finish", "video_id": s["video_id"], "video_state": "PUBLISHED",
        "description": caption, "access_token": token}))
    return s["video_id"]


def caption_for(e):
    title = e["title"].replace("#shorts", "").strip()
    lines = [title, ""]
    if e.get("winner"):
        lines.append("Which country did you pick? Comment it 👇")
    lines.append("New race every day — follow to see if your country wins! 🌍")
    lines += ["", HASHTAGS]
    return "\n".join(lines)


def main(root="social"):
    token = os.environ.get("META_TOKEN", "").strip()
    ig_token = os.environ.get("IG_TOKEN", "").strip()
    page = os.environ.get("FB_PAGE_ID", "").strip() if token else ""
    ig = os.environ.get("IG_USER_ID", "").strip() if (ig_token or token) else ""
    if not (page or ig):
        print("no IG_TOKEN + IG_USER_ID (or META_TOKEN + FB_PAGE_ID) configured - nothing to do")
        return
    ig_graph, ig_tok = (IG_GRAPH, ig_token) if ig_token else (GRAPH, token)
    if ig_token:                     # keep the 60-day Instagram token alive (allowed once it is 24 h old)
        try:
            r = requests.get("https://graph.instagram.com/refresh_access_token", timeout=30,
                             params={"grant_type": "ig_refresh_token", "access_token": ig_token})
            if r.ok and r.json().get("access_token") and r.json()["access_token"] != ig_token:
                print("!! Instagram returned a NEW token - update the IG_TOKEN secret before it expires")
            elif r.ok:
                print(f"Instagram token refreshed (valid {r.json().get('expires_in', 0) // 86400} more days)")
        except Exception as ex:                          # noqa: BLE001
            print("token refresh skipped:", str(ex)[:120])
    now = dt.datetime.now(dt.timezone.utc)
    state = brain.load_state()
    done = state.setdefault("social", {})               # file name -> {"ig": id, "fb": id}
    todo = []
    for log_path in glob.glob(os.path.join(root, "**", "log.json"), recursive=True):
        for e in json.load(open(log_path)):
            if e.get("kind") != "short" or not e.get("file"):
                continue
            at = e.get("publish_at") or "now"
            due = at == "now" or dt.datetime.fromisoformat(at.replace("Z", "+00:00")) <= now + dt.timedelta(minutes=5)
            if due:
                e["_path"] = os.path.join(os.path.dirname(log_path), os.path.basename(e["file"]))
                todo.append(e)
    todo.sort(key=lambda e: e.get("publish_at", ""))
    print(f"== {len(todo)} Short(s) due")
    failed = 0
    for e in todo:
        name = os.path.basename(e["file"])
        rec = done.setdefault(name, {})
        if not os.path.exists(e["_path"]):
            print(f"   {name}: file missing - skipping")
            continue
        cap = caption_for(e)
        for key, enabled in (("ig", ig), ("fb", page)):
            if not enabled or rec.get(key):
                continue
            try:
                if key == "ig":
                    rec[key] = post_instagram(ig, ig_tok, e["_path"], cap, ig_graph)
                else:
                    rec[key] = post_facebook(page, token, e["_path"], cap)
                print(f"   {name}: posted to {'Instagram' if key == 'ig' else 'Facebook'} ({rec[key]})")
            except Exception as ex:                      # noqa: BLE001
                failed += 1
                print(f"!! {name}: {'Instagram' if key == 'ig' else 'Facebook'} failed: {str(ex)[:300]}")
        brain.save_state(state)
    # keep the memory small: forget entries older than ~2 weeks (file names carry the date)
    cutoff = int((now - dt.timedelta(days=14)).strftime("%Y%m%d"))
    for k in list(done):
        digits = "".join(ch for ch in k if ch.isdigit())[:8]
        if digits.isdigit() and len(digits) == 8 and int(digits) < cutoff:
            del done[k]
    brain.save_state(state)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "social")
