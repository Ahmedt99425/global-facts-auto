"""Talks to Buffer. The key comes from the BUFFER_API_KEY secret and is never printed.

usage: python buffer_post.py check      # reads the connected channels, posts nothing
       python buffer_post.py report     # one REPORT line (JSON) per recent post: status, times, link, error; posts nothing
       python buffer_post.py send CHANNEL VIDEO NOTES test|private|public [TIME]   # TIME like 2026-12-24T16:00:00Z
CHANNEL is the full name of the YouTube channel; nothing is sent unless exactly one connected channel has it.
test checks the channel, video, title and text, and sends nothing.
"""
import base64, json, os, re, sys, time, unicodedata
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


def youtube_channels():
    """All connected YouTube channels: [(organisation id, channel)]."""
    found = []
    for org in ask("{ account { organizations { id } } }")["account"]["organizations"]:
        channels = ask("query($o: OrganizationId!) { channels(input: {organizationId: $o}) "
                       "{ id name displayName avatar service isLocked isQueuePaused timezone } }", o=org["id"])["channels"]
        found += [(org["id"], c) for c in channels if c["service"].lower() == SERVICE]
    if not found:
        raise SystemExit("PROBLEM: no YouTube channel is connected to Buffer")
    return found


def plain(name):
    """Name for comparing: same letters in any case, with or without @ and spaces, so handles work too."""
    text = unicodedata.normalize("NFC", name or "").strip().lstrip("@")
    for a, b in (("\u0130", "i"), ("I", "i"), ("\u0131", "i")):       # Turkish dotted and dotless i
        text = text.replace(a, b)
    return "".join(text.casefold().split())


def youtube_channel(wanted):
    """The one channel with this name; stops when none or several fit, so a video cannot go to the wrong place."""
    channels = youtube_channels()
    fits = [(o, c) for o, c in channels if plain(wanted) and plain(wanted) in (plain(c["name"]), plain(c["displayName"]))]
    if len(fits) != 1:
        names = ", ".join(c["displayName"] or c["name"] for _, c in channels)
        raise SystemExit(f"PROBLEM: {len(fits)} channels are called '{wanted}'. Connected: {names}")
    return fits[0]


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


# YouTube categories this automation chooses from (the user's list, 28 Dec 2026). Notes without a Category line keep the old 28.
CATEGORIES = {"1": "Film & Animation", "15": "Pets & Animals", "24": "Entertainment", "27": "Education", "28": "Science & Technology"}
DEFAULT_CATEGORY = "28"


def read_category(text):
    """Takes an optional line 'Category: N' out of the notes; returns (notes without it, category id or '')."""
    found = re.findall(r"^[ \t]*Category:[ \t]*(\d+)[ \t]*$", text, flags=re.M)
    if len(found) > 1:
        raise SystemExit("PROBLEM: the notes have more than one Category line")
    if found and found[0] not in CATEGORIES:
        raise SystemExit(f"PROBLEM: category {found[0]} is not one of " + ", ".join(CATEGORIES))
    return re.sub(r"^[ \t]*Category:[ \t]*\d+[ \t]*\n?", "", text, flags=re.M), (found[0] if found else "")


def read_notes(path):
    """upload.txt -> title, description and category. Buffer has no field for YouTube tags, so they become hashtags."""
    title, body, _ = read_notes_full(path)
    return title, body


def read_notes_full(path):
    text, category = read_category(path.read_text(encoding="utf-8").strip())
    title, body = text.strip().split("\n", 1)
    body, tags = body.rsplit("Tags:", 1)
    hashtags = " ".join("#" + t.strip().replace(" ", "") for t in tags.split(",")[:3])
    body = body.replace("https://", "").replace("<", "").replace(">", "").strip()   # no live links needed
    return title.strip()[:100], f"{body}\n\n{hashtags}"[:4900], category or DEFAULT_CATEGORY


def send(channel, video, notes, privacy, due):
    org, ch = youtube_channel(channel)
    title, text, category = read_notes_full(notes)
    if privacy == "test":
        print(f"TEST ok, nothing sent: {ch['displayName'] or ch['name']} | {title} | {len(text)} characters | "
              f"{video.stat().st_size / 1e6:.1f} MB | {due or 'now'} | category {category}")
        return
    post = {"channelId": ch["id"], "text": text, "schedulingType": "automatic", "needsApproval": False,
            "assets": [{"video": {"id": upload(video, org)}}],
            "metadata": {"youtube": {"title": title, "categoryId": category, "privacy": privacy, "madeForKids": False,
                                     "type": "short"}}}
    post.update({"mode": "customScheduled", "dueAt": due} if due else {"mode": "shareNow"})
    result = ask("mutation($i: CreatePostInput!) { createPost(input: $i) { __typename "
                 "... on PostActionSuccess { post { id } } ... on MutationError { message } } }", i=post)["createPost"]
    if "post" not in result:
        raise SystemExit(f"PROBLEM: Buffer did not accept the post: {result.get('message', result)}")
    print(f"SENT to {ch['displayName'] or ch['name']}: {title} | {privacy} | {due or 'now'} | category {category} | post {result['post']['id']}")


def status(org, ch):
    """Shows how the latest posts ended up."""
    data = ask("query($i: PostsInput!) { posts(first: 5, input: $i) { edges { node "
               "{ status dueAt sentAt externalLink error { message } } } } }",
               i={"organizationId": org, "filter": {"channelIds": [ch["id"]]}})
    for e in data["posts"]["edges"]:
        n = e["node"]
        print("POST", n["status"], "| due", n["dueAt"], "| sent", n["sentAt"],
              "| error:", (n["error"] or {}).get("message"), "| link:", "yes" if n["externalLink"] else "no")


def report():
    """One REPORT line per recent post of every connected YouTube channel, for the panel's publish tracking."""
    for org, ch in youtube_channels():
        data = ask("query($i: PostsInput!) { posts(first: 50, input: $i) { edges { node "
                   "{ id status dueAt sentAt externalLink error { message } } } } }",
                   i={"organizationId": org, "filter": {"channelIds": [ch["id"]]}})
        for e in data["posts"]["edges"]:
            n = e["node"]
            print("REPORT " + json.dumps({"channel": ch["displayName"] or ch["name"], "post": n["id"], "status": n["status"],
                                          "dueAt": n["dueAt"], "sentAt": n["sentAt"], "link": n["externalLink"],
                                          "error": (n["error"] or {}).get("message")}, ensure_ascii=False))


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        for org, ch in youtube_channels():
            print("OK channel:", ch["displayName"] or ch["name"], "| locked:", ch["isLocked"],
                  "| paused:", ch["isQueuePaused"], "| timezone:", ch["timezone"])
            status(org, ch)
    elif sys.argv[1:] == ["report"]:
        report()
    elif len(sys.argv) in (6, 7) and sys.argv[1] == "send" and sys.argv[5] in ("test", "private", "public"):
        send(sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]), sys.argv[5], sys.argv[6] if len(sys.argv) == 7 else "")
    else:
        raise SystemExit(__doc__)
