"""Reads the newest published post of one channel (title text and link). Changes nothing."""
import sys
from buffer_post import ask, youtube_channel
org, ch = youtube_channel(sys.argv[1])
d = ask("query($i: PostsInput!) { posts(first: 4, input: $i) { edges { node { status sentAt externalLink text } } } }",
        i={"organizationId": org, "filter": {"channelIds": [ch["id"]]}})
for e in d["posts"]["edges"]:
    n = e["node"]
    if n["status"] == "sent":
        print("PEEK", n["sentAt"], "|", n["externalLink"], "|", " ".join((n["text"] or "").split())[:160])
