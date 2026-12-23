"""Talks to Buffer. The key comes from the BUFFER_API_KEY secret and is never printed.

usage: python buffer_post.py check      # reads the connected channels, posts nothing
       python buffer_post.py send VIDEO NOTES private|public [TIME]   # TIME like 2026-12-24T16:00:00Z
"""
import base64, os, sys, time
from pathlib import Path

import requests

API = "https://api.buffer.com"
SERVICE = "youtube"


def key_shape(key):
    """Describes a wrong paste without revealing the key."""
    if key.lower().startswith("http"):
        return "the saved text is a web address"
    if "BUFFER_API_KEY" in key or "github-shorts" in key:
        return "the saved text is a name, not the key"
    if any(c.isspace() for c in key):
        return "the saved text has spaces or line breaks inside"
    if "*" in key or "\u2022" in key or "..." in key or "\u2026" in key:
        return "the saved text is a hidden or shortened key"
    if not key.isascii():
        return "the saved text has unusual characters"
    return "the saved text is very short" if len(key) < 20 else "the saved text looks like a key"


def ask(query, **variables):
    key = os.environ.get("BUFFER_API_KEY", "").strip()
    if not key:
        raise SystemExit("PROBLEM: the BUFFER_API_KEY secret is missing or empty")
    r = requests.post(API, json={"query": query, "variables": variables},
                      headers={"Authorization": f"Bearer {key}"}, timeout=60)
    if r.status_code in (401, 403):
        raise SystemExit(f"PROBLEM: Buffer refused the key (HTTP {r.status_code}); {key_shape(key)}; "
                         f"Buffer says: {r.text[:200].replace(key, '***')}")
    try:
        body = r.json()
    except ValueError:
        raise SystemExit(f"PROBLEM: unexpected answer from Buffer (HTTP {r.status_code})")
    if body.get("errors"):
        raise SystemExit("PROBLEM: " + "; ".join(e.get("message", "?") for e in body["errors"]))
    return body["data"]


def youtube_channel():
    """The one connected YouTube channel: (organisation id, channel)."""
    found = []
    for org in ask("{ account { organizations { id } } }")["account"]["organizations"]:
        channels = ask("query($o: OrganizationId!) { channels(input: {organizationId: $o}) "
                       "{ id name displayName avatar service isLocked isQueuePaused timezone } }", o=org["id"])["channels"]
        found += [(org["id"], c) for c in channels if c["service"].lower() == SERVICE]
    if len(found) != 1:
        raise SystemExit(f"PROBLEM: expected one YouTube channel in Buffer, found {len(found)}")
    return found[0]


def upload(path, org):
    """Stores the video at Buffer and waits until it can be used."""
    key = os.environ["BUFFER_API_KEY"].strip()
    meta = {"filename": path.name, "organizationId": org}
    r = requests.post("https://uploads.buffer.com/uploads", data=path.read_bytes(), timeout=600, headers={
        "Authorization": f"Bearer {key}", "Tus-Resumable": "1.0.0",
        "Content-Type": "application/offset+octet-stream", "Upload-Length": str(path.stat().st_size),
        "Upload-Metadata": ",".join(f"{k} {base64.b64encode(v.encode()).decode()}" for k, v in meta.items())})
    if r.status_code not in (200, 201, 202):
        raise SystemExit(f"PROBLEM: video upload failed (HTTP {r.status_code}): {r.text[:200]}")
    asset = r.json()
    wait = 5
    while asset.get("status") != "ready":
        if asset.get("status") == "failed" or wait > 160:
            raise SystemExit("PROBLEM: Buffer could not process the video")
        time.sleep(min(wait, 60))
        wait *= 2
        edges = ask("query($i: AssetsInput!) { assets(input: $i) { edges { node { id status } } } }",
                    i={"organizationId": org, "ids": [asset["id"]]})["assets"]["edges"]
        asset = next((e["node"] for e in edges if e["node"]["id"] == asset["id"]), asset)
    return asset["id"]


def read_notes(path):
    """upload.txt -> title and description. Buffer has no field for YouTube tags, so they become hashtags."""
    title, body = path.read_text(encoding="utf-8").strip().split("\n", 1)
    body, tags = body.rsplit("Tags:", 1)
    hashtags = " ".join("#" + t.strip().replace(" ", "") for t in tags.split(",")[:3])
    body = body.replace("https://", "").replace("<", "").replace(">", "").strip()   # no live links needed
    return title.strip()[:100], f"{body}\n\n{hashtags}"[:4900]


def send(video, notes, privacy, due):
    org, ch = youtube_channel()
    title, text = read_notes(notes)
    post = {"channelId": ch["id"], "text": text, "schedulingType": "automatic", "needsApproval": False,
            "assets": [{"video": {"id": upload(video, org)}}],
            "metadata": {"youtube": {"title": title, "categoryId": "28", "privacy": privacy, "madeForKids": False,
                                     "type": "short"}}}
    post.update({"mode": "customScheduled", "dueAt": due} if due else {"mode": "shareNow"})
    result = ask("mutation($i: CreatePostInput!) { createPost(input: $i) { __typename "
                 "... on PostActionSuccess { post { id } } ... on MutationError { message } } }", i=post)["createPost"]
    if "post" not in result:
        raise SystemExit(f"PROBLEM: Buffer did not accept the post: {result.get('message', result)}")
    print(f"SENT to {ch['displayName'] or ch['name']}: {title} | {privacy} | {due or 'now'}")


def status():
    """Shows how the latest posts ended up."""
    org, ch = youtube_channel()
    data = ask("query($i: PostsInput!) { posts(first: 5, input: $i) { edges { node "
               "{ status dueAt sentAt externalLink error { message } } } } }",
               i={"organizationId": org, "filter": {"channelIds": [ch["id"]]}})
    for e in data["posts"]["edges"]:
        n = e["node"]
        print("POST", n["status"], "| due", n["dueAt"], "| sent", n["sentAt"],
              "| error:", (n["error"] or {}).get("message"), "| link:", "yes" if n["externalLink"] else "no")


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        _, ch = youtube_channel()
        print("OK channel:", ch["displayName"] or ch["name"], "| locked:", ch["isLocked"],
              "| paused:", ch["isQueuePaused"], "| timezone:", ch["timezone"])
        status()
        if "--picture" in os.environ.get("EXTRA", ""):
            print("NAMES", ch["name"], "|", ch["displayName"])
            pic = requests.get(ch["avatar"], timeout=30)
            print("PICTURE", pic.status_code, pic.headers.get("content-type"), base64.b64encode(pic.content).decode())
    elif len(sys.argv) in (5, 6) and sys.argv[1] == "send" and sys.argv[4] in ("private", "public"):
        send(Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], sys.argv[5] if len(sys.argv) == 6 else "")
    else:
        raise SystemExit(__doc__)
