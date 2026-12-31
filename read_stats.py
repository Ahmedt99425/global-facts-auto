"""Reads the public view, like and comment counts of the channel's recent uploads. Changes nothing."""
import json, sys
from youtube_localize import token, channel, uploads, call
tok = token(); ch = channel(tok, sys.argv[1])
s = call("GET", "channels", tok, params={"part": "statistics,status", "mine": "true"})["items"][0]
print("CHANNEL", json.dumps({"stats": s["statistics"], "kids": s["status"].get("madeForKids")}))
ids = ",".join(v for v, _ in uploads(tok, ch))
for v in call("GET", "videos", tok, params={"part": "snippet,statistics,status,contentDetails", "id": ids})["items"]:
    print("STAT", json.dumps({"id": v["id"], "title": v["snippet"]["title"], "at": v["snippet"]["publishedAt"], "s": v["statistics"],
          "kids": v["status"].get("madeForKids"), "len": v["contentDetails"].get("duration"),
          "blocked": v["contentDetails"].get("regionRestriction"), "claims": v["contentDetails"].get("licensedContent")}, ensure_ascii=False))
