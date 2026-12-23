"""Talks to Buffer. The key comes from the BUFFER_API_KEY secret and is never printed.

usage: python buffer_post.py check      # reads the connected channels, posts nothing
"""
import os, sys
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
                       "{ id name displayName service isLocked isQueuePaused timezone } }", o=org["id"])["channels"]
        found += [(org["id"], c) for c in channels if c["service"].lower() == SERVICE]
    if len(found) != 1:
        raise SystemExit(f"PROBLEM: expected one YouTube channel in Buffer, found {len(found)}")
    return found[0]


def show_type(name):
    t = ask("query($n: String!) { __type(name: $n) { inputFields { name type { name kind ofType { name kind ofType { name } } } } "
            "enumValues { name } } }", n=name)["__type"]
    if not t:
        return print("type", name, "not found")
    for f in t["inputFields"] or []:
        k = f["type"]
        print(f"  {name}.{f['name']}: {k['kind']} {k['name'] or ''} {(k['ofType'] or {}).get('name') or ''}")
    if t["enumValues"]:
        print(f"  {name}:", ", ".join(v["name"] for v in t["enumValues"]))


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        _, ch = youtube_channel()
        print("OK channel:", ch["displayName"] or ch["name"], "| locked:", ch["isLocked"],
              "| paused:", ch["isQueuePaused"], "| timezone:", ch["timezone"])
        for t in ("CreatePostInput", "PostInputMetaData", "YoutubePostMetadataInput", "YoutubePrivacy", "ShareMode"):
            try:
                show_type(t)
            except SystemExit as e:
                print(t, e)
    else:
        raise SystemExit(__doc__)
