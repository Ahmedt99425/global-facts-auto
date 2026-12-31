"""Reads the channel's own name, description and keywords, and recent view counts. Changes nothing."""
import json, sys
from youtube_localize import token, channel, uploads, call
tok = token(); ch = channel(tok, sys.argv[1])
c = call("GET", "channels", tok, params={"part": "snippet,brandingSettings,statistics", "mine": "true"})["items"][0]
print("CHANNEL", json.dumps({"title": c["snippet"]["title"], "desc": c["snippet"]["description"], "kw": c["brandingSettings"]["channel"].get("keywords"), "loc": c["snippet"].get("localized", {}).get("description"), "subs": c["statistics"].get("subscriberCount")}, ensure_ascii=False))
ids = ",".join(v for v, _ in uploads(tok, ch))
for v in call("GET", "videos", tok, params={"part": "snippet,statistics,localizations", "id": ids})["items"]:
    print("STAT", json.dumps({"title": v["snippet"]["title"], "at": v["snippet"]["publishedAt"], "views": v["statistics"].get("viewCount"), "langs": sorted(v.get("localizations", {}))}, ensure_ascii=False))
